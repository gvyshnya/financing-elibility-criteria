CONFIG = {
    "CL": {
        "unjustCarRejectionDays": 90,
        "accountBlockedDays": 180,
        "paymentDelayedDays": 90,
        "paymentDelayedThreshold": 7,
    }
}


def load_country_config(country: str):
    return CONFIG[country]
