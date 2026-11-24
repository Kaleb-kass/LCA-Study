"""Sparse polynomial-chaos surrogate (degree 2) with analytic Sobol indices.

Inputs are the parameter quantiles u in [0, 1]^d (uniform), for which orthonormal Legendre polynomials are the
natural basis. Basis: 1; phi1(u_i) = sqrt(3) t; phi2(u_i) = sqrt(5) (3 t^2 - 1) / 2 with t = 2u - 1; and the
pairwise products phi1(u_i) phi1(u_j). The coefficients are fitted by cross-validated Lasso (sparse).
Because the basis is orthonormal, the variance of the surrogate is the sum of squared coefficients and the Sobol
indices follow directly from them, with no extra sampling:
    S_i  = (c_{1,i}^2 + c_{2,i}^2) / V
    ST_i = S_i + sum_j c_{ij}^2 / V
"""
import warnings

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.linear_model import LassoCV


class PCE2(BaseEstimator, RegressorMixin):
    def features(self, X: np.ndarray) -> np.ndarray:
        t = 2 * np.asarray(X) - 1
        p1 = np.sqrt(3) * t
        p2 = np.sqrt(5) * (3 * t ** 2 - 1) / 2
        iu, ju = np.triu_indices(t.shape[1], k=1)
        return np.hstack([p1, p2, p1[:, iu] * p1[:, ju]])

    def fit(self, X, y):
        self.d_ = np.asarray(X).shape[1]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.lasso_ = LassoCV(cv=5, alphas=30, max_iter=50_000, random_state=0).fit(self.features(X), y)
        return self

    def predict(self, X):
        return self.lasso_.predict(self.features(X))

    def sobol_analytic(self):
        """(first-order, total-order) Sobol indices implied by the fitted coefficients."""
        d, c = self.d_, self.lasso_.coef_
        c1, c2, cij = c[:d], c[d:2 * d], c[2 * d:]
        iu, ju = np.triu_indices(d, k=1)
        v = np.sum(c ** 2)
        s1 = (c1 ** 2 + c2 ** 2) / v
        inter = np.zeros(d)
        np.add.at(inter, iu, cij ** 2)
        np.add.at(inter, ju, cij ** 2)
        return s1, s1 + inter / v
