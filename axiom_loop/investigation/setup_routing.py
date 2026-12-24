"""Fit cold-start route cost using calibration cases and pre-execution features."""
import math
import numpy as np

ROUTES = ("direct", "dense_cache", "certified")


def features(dimension, order, count, bits):
    d = math.log2(dimension)
    k = math.log2(order+1) if order is not None else d
    q = math.log2(count)
    return [1.0,d,k,q,math.log2(bits),d*q,k*q,float(order is None)]


def fit(rows):
    models = {}
    for route in ROUTES:
        eligible = [r for r in rows if route in r["train_cost_ns"]]
        design = np.array([features(*r["features"]) for r in eligible])
        target = np.log([r["train_cost_ns"][route] for r in eligible])
        penalty = 0.1*np.eye(design.shape[1])
        penalty[0,0] = 1e-8
        models[route] = np.linalg.solve(design.T@design+penalty,design.T@target).tolist()
    return models


def select(models, dimensions, order, count, bits):
    x = features(dimensions,order,count,bits)
    eligible = ROUTES if order is not None else ROUTES[:2]
    return min(eligible,key=lambda route: np.dot(models[route],x))
