from flask import Flask, request, Response

import config
import utils

import os

import google.cloud.logging
client = google.cloud.logging.Client()
client.get_default_handler()
client.setup_logging()

import logging


auth_url = os.environ.get("AUTH_URL")
financing_url = os.environ.get("FINANCE_URL")
app = Flask(__name__)


@app.route("/", methods=["POST"])
def start(request=None):
    request_json = request.get_json(silent=True, force=True) #Force is required by the gcp scheduler
    country = request_json["country"]
    logging.info("country config loaded")
    country_config = config.load_country_config(country)
    result = utils.upload_to_gql_endpoint(
        utils.merge_dealers_dataframes(
            utils.get_dealers_unjustified_rejections_late_payment(
                country,
                country_config["unjustCarRejectionDays"],
                country_config["paymentDelayedDays"],
                country_config["paymentDelayedThreshold"],
            ),
            utils.get_dealers_blocked(country, country_config["accountBlockedDays"]),
        ),
        country,
        financing_url,
        utils.get_token(auth_url),
    )
    if result.get("upsertEligibilityCriteria") is not True:
        logging.error("Token created, File generated but Issues from API when uploading")
        raise ValueError(
            "Token created, File generated but Issues from API when uploading"
        )
    return Response(status=200, response=f"Success! Country {country} file generated.")

