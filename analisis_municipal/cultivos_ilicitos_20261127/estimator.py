"""Absorbed PPML with unit slopes, explicit separation checks, and score inference.

Extension of the project's IRLS estimator. Linear programming detects recession
directions: positive observations have Dv=0; zeros have Dv<=0. Only separated
zero observations are removed. Unit and state-year effects are nested in state
clusters, so the CR1 correction counts structural coefficients as in prior work.
"""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy import linalg, sparse, stats
from scipy.optimize import linprog
from threadpoolctl import threadpool_limits
threadpool_limits(1)


class Absorber:
    def __init__(self, d, trend=False):
        self.u = pd.factorize(d.cvegeo)[0]
        self.s = pd.factorize(d.fe_stateyear if 'fe_stateyear' in d else d.state*10000+d.year)[0]
        self.t = d.year.to_numpy(float) - d.year.mean()
        self.trend = trend
        self.blocks=[]
        for state in sorted(d.state.unique()):
            ix=np.flatnonzero(d.state.to_numpy()==state)
            _,u=np.unique(self.u[ix],return_inverse=True)
            _,s=np.unique(self.s[ix],return_inverse=True)
            self.blocks.append((ix,u,s))
        self.small_calendar_blocks=all(s.max()<60 for _,_,s in self.blocks)

    def residualize(self, a, weights=None, tol=1e-12):
        a = np.asarray(a, float).copy()
        if a.ndim == 1:
            a = a[:, None]
        w = np.ones(len(a)) if weights is None else np.asarray(weights, float)
        if self.small_calendar_blocks:
            # Exact Frisch–Waugh projection within each state. Small calendar
            # blocks avoid an inaccurate stopping rule when fractional outcomes
            # give very large working responses in nearly zero-weight rows.
            out=np.empty_like(a)
            for ix,u,s in self.blocks:
                v=w[ix];t=self.t[ix];D=np.eye(s.max()+1)[s]
                B=np.column_stack([a[ix],D]);wu=np.bincount(u,weights=v)
                if self.trend:
                    tc=t-np.bincount(u,weights=v*t)[u]/wu[u]
                    norm=np.bincount(u,weights=v*tc*tc)
                for j in range(B.shape[1]):
                    B[:,j]-=np.bincount(u,weights=v*B[:,j])[u]/wu[u]
                    if self.trend:
                        slope=np.divide(np.bincount(u,weights=v*tc*B[:,j]),norm,out=np.zeros_like(norm),where=norm>1e-28)
                        B[:,j]-=tc*slope[u]
                Y=B[:,:a.shape[1]];Z=B[:,a.shape[1]:];root=np.sqrt(v)
                # Weighted QR/SVD rather than normal equations preserves the
                # rank deficiency from the state-level location/trend references.
                coef=linalg.lstsq(Z*root[:,None],Y*root[:,None],cond=1e-11,lapack_driver='gelsy')[0]
                out[ix]=Y-Z@coef
            return out
        wu = np.bincount(self.u, weights=w)
        ws = np.bincount(self.s, weights=w)
        if self.trend:
            tc = self.t - np.bincount(self.u, weights=w*self.t)[self.u]/wu[self.u]
            norm = np.bincount(self.u, weights=w*tc**2)
        # Sparse fractional outcomes can create an enormous working response in
        # a nearly zero-weight row. A shared unweighted tolerance then stops all
        # regressor projections prematurely. Check each column in the weighted
        # norm of the least-squares problem, invariant to rescaling all weights.
        root=np.sqrt(w/np.mean(w))
        threshold=tol*(1+np.max(np.abs(a)*root[:,None],axis=0))
        for _ in range(4000):
            old = a.copy()
            for j in range(a.shape[1]):
                a[:, j] -= np.bincount(self.u, weights=w*a[:, j])[self.u]/wu[self.u]
                if self.trend:
                    numer = np.bincount(self.u, weights=w*tc*a[:, j])
                    slope = np.divide(numer, norm, out=np.zeros_like(norm), where=norm>1e-24)
                    a[:, j] -= tc*slope[self.u]
                a[:, j] -= np.bincount(self.s, weights=w*a[:, j])[self.s]/ws[self.s]
            if np.all(np.max(np.abs(a-old)*root[:,None],axis=0) < threshold):
                return a
        raise RuntimeError('Absorption did not converge')


def design(d, xs, trend):
    a = Absorber(d, trend)
    n = len(d); row = np.arange(n); nu = a.u.max()+1; ns = a.s.max()+1
    # Remove the exact state-level location/trend normalizations. Unit
    # intercepts span a common state intercept; unit slopes also span a common
    # state trend. Dropping one (two) reference state-years retains the same
    # column space and substantially stabilizes the separation LP.
    minimum=d.groupby('state').year.transform('min').to_numpy()
    maximum=d.groupby('state').year.transform('max').to_numpy()
    retain=(d.year.to_numpy()!=minimum)
    if trend:retain&=d.year.to_numpy()!=maximum
    time=sparse.csr_matrix((np.ones(n),(row,a.s)),shape=(n,ns))
    time=time[:,np.unique(a.s[retain])]
    parts = [sparse.csr_matrix((np.ones(n), (row, a.u)), shape=(n, nu)),time]
    if trend:
        tc=a.t-np.bincount(a.u,weights=a.t)[a.u]/np.bincount(a.u)[a.u]
        slope=sparse.csr_matrix((tc,(row,a.u)),shape=(n,nu))
        slope.eliminate_zeros()
        parts.append(slope[:,np.asarray(slope.getnnz(axis=0)).ravel()>0])
    x = d[xs].to_numpy(float)
    if len(xs):
        scale = np.maximum(np.max(np.abs(x),axis=0), 1e-8)
        parts.append(sparse.csr_matrix(x/scale))
    return sparse.hstack(parts, format='csr')


def remove_separation(d, y, xs, trend=False, check_lp=False):
    d = d.copy()
    initial = len(d)
    for _ in range(30):
        timekey = 'fe_stateyear' if 'fe_stateyear' in d else ['state', 'year']
        keep = (d.groupby('cvegeo')[y].transform('sum').gt(0)
                & d.groupby(timekey)[y].transform('sum').gt(0))
        if keep.all():
            break
        d = d.loc[keep].copy()
    lp_removed = 0
    if check_lp:
        for iteration in range(20):
            # A unit with only positive observations and at most two dates
            # (one without slopes) is saturated by its own nuisance terms.
            # Its rows impose no restriction on separating other observations.
            size=d.groupby('cvegeo')[y].transform('size')
            allpositive=d.groupby('cvegeo')[y].transform('min').gt(0)
            active=~(allpositive&size.le(2 if trend else 1))
            check=d.loc[active]
            D = design(check, xs, trend)
            zero = check[y].to_numpy()==0
            if not zero.any():
                break
            obj = np.asarray(D[zero].sum(axis=0)).ravel()
            lp = linprog(obj, A_ub=D[zero], b_ub=np.zeros(zero.sum()),
                         A_eq=D[~zero], b_eq=np.zeros((~zero).sum()),
                         bounds=(-1, 1), method='highs',
                         options={'dual_feasibility_tolerance': 1e-8,
                                  'primal_feasibility_tolerance': 1e-8})
            if not lp.success:
                # Redundant FE/slope columns can defeat HiGHS presolve even
                # though the zero direction is necessarily feasible. Retry
                # the original sparse constraints without presolve.
                for method in ['highs-ipm','highs-ds']:
                    lp = linprog(obj,A_ub=D[zero],b_ub=np.zeros(zero.sum()),
                        A_eq=D[~zero],b_eq=np.zeros((~zero).sum()),
                        bounds=(-1,1),method=method,
                        options={'presolve':False,'primal_feasibility_tolerance':1e-8,
                                 'dual_feasibility_tolerance':1e-8})
                    if lp.success:break
            if not lp.success:
                raise RuntimeError('Separation LP failed: '+lp.message)
            direction = D@lp.x
            assert np.max(np.abs(direction[~zero])) < 2e-6
            assert direction[zero].max() < 2e-6
            separated_check = zero & (direction < -1e-6)
            separated=np.zeros(len(d),dtype=bool)
            separated[np.flatnonzero(active.to_numpy())]=separated_check
            if not separated.any():
                break
            lp_removed += int(separated.sum())
            print('SEPARATION', y, 'trend', trend, 'pass', iteration,
                  'zeros removed', int(separated.sum()), flush=True)
            d = d.loc[~separated].copy()
        else:
            raise RuntimeError('Separation did not terminate')
    return d, dict(initial_n=initial, separated_n=initial-len(d),
                   lp_separated_zeros=lp_removed)


@dataclass
class Fit:
    data: object
    beta: object
    covariance: object
    mu: object
    residual_x: object
    absorber: object
    rows: list
    diagnostics: dict


def fit(d, y, xs, model, trend=False, offset='population', check_lp=False,
        weights=None, maxiter=1000):
    d = d.dropna(subset=[y, offset]+xs).copy()
    d, diagnostics = remove_separation(d, y, xs, trend, check_lp)
    a = Absorber(d, trend)
    X = d[xs].to_numpy(float); Y = d[y].to_numpy(float)
    off = np.log(d[offset].to_numpy(float))
    sampling = np.ones(len(d)) if weights is None else d[weights].to_numpy(float)
    mu = Y.mean()+Y/2; eta = np.log(mu)
    previous = -np.inf
    for iteration in range(maxiter):
        irls = mu*sampling
        z = eta+(Y-mu)/mu-off
        partial = a.residualize(np.column_stack([z, X]), irls)
        xw = partial[:, 1:]
        beta = linalg.lstsq(xw*np.sqrt(irls[:, None]), partial[:, 0]*np.sqrt(irls))[0]
        target = z-(partial[:, 0]-xw@beta)+off
        for damping in range(30):
            en = eta+(target-eta)/2**damping
            mn = np.exp(np.clip(en, -700, 35))
            ll = float(np.sum(sampling*(Y*en-mn)))
            if ll >= previous-1e-7:
                break
        eta, mu = en, mn
        if abs(ll-previous)/(1+abs(ll)) < 1e-12 and damping==0:
            # Small log-likelihood changes alone can stop sparse area-outcome
            # models before their unit-slope moments have converged. Require
            # nuisance score conditions at the stopping point as well.
            error=sampling*(Y-mu)
            nuisance=max(np.abs(np.bincount(g,weights=error)).sum()
                         for g in [a.u,a.s])/(1+np.sum(sampling*Y))
            if trend:
                nuisance=max(nuisance,np.abs(np.bincount(a.u,
                    weights=a.t*error)).sum()/(1+np.sum(sampling*Y)))
            if nuisance<1.8e-6:
                break
        previous = ll
    else:
        globals()['_last_failed_fit']=dict(data=d,beta=beta,eta=eta,mu=mu,xs=xs,offset=off,trend=trend)
        print('CONVERGENCE DIAGNOSTIC',model,y,'damping',damping,'loglik',ll,
              'effect moment',float(np.abs(np.bincount(a.u,weights=sampling*(Y-mu))).sum()/(1+np.sum(sampling*Y))),flush=True)
        raise RuntimeError(f'PPML convergence failed: {model} {y}')
    xw = a.residualize(X, sampling*mu)
    structural_score = np.max(np.abs(xw.T@(sampling*(Y-mu))))/(1+np.sum(sampling*Y))
    effect_score = max(np.abs(np.bincount(g, weights=sampling*(Y-mu))).sum()
                       for g in [a.u, a.s])/(1+np.sum(sampling*Y))
    trend_score = (np.abs(np.bincount(a.u, weights=a.t*sampling*(Y-mu))).sum()
                   /(1+np.sum(sampling*Y))) if trend else 0.
    if max(structural_score, effect_score, trend_score)>2e-6:
        raise RuntimeError(f'Score check failed {model}: {structural_score,effect_score,trend_score}')
    bread = linalg.inv((xw*(sampling*mu)[:, None]).T@xw)
    g = pd.factorize(d.state)[0]; G = g.max()+1
    scores = np.array([np.bincount(g, weights=xw[:, j]*sampling*(Y-mu)) for j in range(len(xs))])
    correction = G/(G-1)*(len(d)-1)/(len(d)-len(xs))
    V = correction*bread@(scores@scores.T)@bread
    crit = stats.t.ppf(.975, G-1)
    rows = []
    for j, term in enumerate(xs):
        b = beta[j]; se = np.sqrt(V[j,j]); lo=b-crit*se; hi=b+crit*se
        rows.append(dict(model=model, outcome=y, term=term, beta=b, se=se,
                         lo=lo, hi=hi, p=2*stats.t.sf(abs(b/se), G-1),
                         effect_pct=100*np.expm1(.1*b), lo_pct=100*np.expm1(.1*lo),
                         hi_pct=100*np.expm1(.1*hi), n=len(d),
                         municipalities=d.cvegeo.nunique(), clusters=G,
                         events=Y.sum(), trend=trend))
    diagnostics.update(iterations=iteration+1, structural_score=structural_score,
                       effect_score=effect_score, trend_score=trend_score,
                       loglik_without_constant=ll, min_mu=mu.min(), max_mu=mu.max())
    return Fit(d, beta, V, mu, xw, a, rows, diagnostics)


def score_test(d, y, tested, controls, trend=False, draws=19999, offset='population'):
    null = fit(d, y, controls, 'restricted_null', trend=trend, offset=offset)
    a = null.absorber.residualize(null.data[[tested]+controls].to_numpy(float), null.mu)
    x = a[:, 0]-a[:, 1:]@linalg.lstsq(a[:, 1:]*np.sqrt(null.mu[:, None]), a[:, 0]*np.sqrt(null.mu))[0]
    g = pd.factorize(null.data.state)[0]; G=g.max()+1
    score = np.bincount(g, weights=x*(null.data[y].to_numpy()-null.mu))
    signs = np.random.default_rng(20261118).choice([-1, 1], size=(draws, G))
    p = (1+np.sum(np.abs(signs@score)>=abs(score.sum())))/(draws+1)
    information = np.bincount(g, weights=null.mu*x*x)
    shares = information/information.sum()
    return dict(score_p=p, effective_states=1/np.sum(shares**2),
                max_state_leverage=shares.max(), score_n=len(null.data))


def common_sample():
    from pathlib import Path
    t=Path(__file__).resolve().parent.parent/'tercera_fase_publica'
    d=pd.read_csv(t/'panel_temporal_espacial_2010_2025.csv.gz', dtype={'cvegeo':str})
    needed=['homicide','firearm','loss','loss_lag','fire_lag','n_loss_lag',
            'n_fire_lag','n_homicide_rate10_lag','n_firearm_rate10_lag']
    d=d[d.year.between(2011,2025)&d.population.gt(0)].dropna(subset=needed)
    ids=d.groupby('cvegeo').year.nunique()
    d=d[d.cvegeo.isin(ids[ids.eq(15)].index)].copy()
    assert d.cvegeo.nunique()==2456
    return d


XS=['loss_lag','n_loss_lag','fire_lag','n_fire_lag']
