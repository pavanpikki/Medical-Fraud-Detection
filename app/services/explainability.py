import os
import numpy as np


def explain_prediction(model, X, feature_names):
    try:
        import shap
        if hasattr(model, "feature_importances_"):
            values = model.feature_importances_
        elif hasattr(model, "coef_"):
            values = np.abs(model.coef_[0])
        else:
            values = np.zeros(len(feature_names))
        ranked = sorted(zip(feature_names, values), key=lambda item: item[1], reverse=True)
        return [
            {"feature": name, "impact": "High" if float(value) >= 0.2 else "Moderate", "value": float(value)}
            for name, value in ranked[:5]
        ]
    except Exception:
        return [{"feature": "Model explanation", "impact": "Unavailable", "value": 0}]
