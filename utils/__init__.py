import pandas as pd

from google.cloud import bigquery
from google.cloud import storage

import gcsfs

import datetime
import os
import base64

from gql import gql, Client
from gql.transport.requests import RequestsHTTPTransport

import google.cloud.logging
client = google.cloud.logging.Client()
client.get_default_handler()
client.setup_logging()

import logging


AUTH_FINANCING_BOT_USERNAME = os.environ.get("AUTH_FINANCING_BOT_USERNAME")
AUTH_FINANCING_BOT_PASSWORD = os.environ.get("AUTH_FINANCING_BOT_PASSWORD")
GCP_PROJECT_NAME = os.environ.get("GCP_PROJECT_NAME")
GCP_BUCKET_NAME = os.environ.get("GCP_BUCKET_NAME")
GCP_BUCKET_PROJECT = os.environ.get("DATA_PROJECT_NAME")
fs = gcsfs.GCSFileSystem(project=GCP_BUCKET_PROJECT)


def get_token(url: str) -> str:
    auth_transport = RequestsHTTPTransport(
        url=url,
        use_json=True,
        headers={"Content-type": "application/json",},
        verify=False,
        retries=3,
    )

    client = Client(transport=auth_transport, fetch_schema_from_transport=True,)
    query_auth = gql(
        '''
        {login(
            email:"'''
        + AUTH_FINANCING_BOT_USERNAME
        + '''"
            password:"'''
        + AUTH_FINANCING_BOT_PASSWORD
        + """"
        ){token}}
        """
    )
    logging.info("Auth request created")
    return client.execute(query_auth)["login"]["token"]


def upload_to_gql_endpoint(data: pd.DataFrame, country: str, url: str, token: str):
    encoded_file = base64.b64encode(str.encode(data.to_json(orient="records")))

    financing_transport = RequestsHTTPTransport(
        url=url,
        use_json=True,
        headers={
            "Content-type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        verify=False,
        retries=3,
    )

    client = Client(transport=financing_transport, fetch_schema_from_transport=True,)

    query_financing = gql(
        '''
        mutation {
            upsertEligibilityCriteria(
            file:"'''
        + encoded_file.decode("utf-8")
        + '''"
            country:"'''
        + country
        + """"
            )
        }
        """
    )
    logging.info("starting upload to endpoint")    
    try:
        result = client.execute(query_financing)
    except Exception as e:
        logging.error(e)
        raise e
    return result
         

def get_dealers_unjustified_rejections_late_payment(
    country: str,
    unjustCarRejectionDays: int = 90,
    paymentDelayedDays: int = 90,
    paymentDelayedThreshold: int = 7,
) -> pd.DataFrame:
    sql_EU_query = f"""WITH UnjustifiedRejections AS (
                    SELECT
                    sold_to_id AS dealerId,
                    COUNT(DISTINCT car_id) AS NumberOfUnjustifiedCarRejections
                    FROM `{GCP_PROJECT_NAME}.semantics_central.Cars`
                    WHERE 1=1 
                    AND DATE(car_sold_date) >= DATE_SUB(CURRENT_DATE(), INTERVAL {unjustCarRejectionDays} DAY)
                    AND country_id = '{country}'
                    AND car_selling_status = 'RETURNED'
                    AND STARTS_WITH(LOWER(selling_status_reason), 'unjustified')
                    GROUP BY sold_to_id)
                    , LatePayments AS (
                    SELECT
                    sold_to_id AS dealerId,
                    COUNT(IF(DATETIME_DIFF(latest_incoming_payment_date, confirmed_at_date , DAY) > {paymentDelayedThreshold}, car_id, NULL)) AS NumberOfCarsWithLatePayment
                    FROM `{GCP_PROJECT_NAME}.semantics_central.Cars`
                    WHERE 1=1
                    AND DATE(car_sold_date) >= DATE_SUB(CURRENT_DATE(), INTERVAL {paymentDelayedDays} DAY) 
                    AND country_id = '{country}' 
                    AND car_selling_price_car > 10
                    AND (sold_to_id IS NOT NULL AND sold_to_id <> '')
                    GROUP BY sold_to_id 
                    HAVING NumberOfCarsWithLatePayment > 0
                    )

                    SELECT
                    d.dealer_id as dealerId, 
                    COALESCE(NumberOfUnjustifiedCarRejections, 0) AS unjustCarRejection,
                    COALESCE(NumberOfCarsWithLatePayment, 0) AS paymentDelayed
                    FROM `{GCP_PROJECT_NAME}.semantics_central.Dealers` AS d
                    LEFT JOIN UnjustifiedRejections AS ur on d.dealer_id = ur.dealerId
                    LEFT JOIN LatePayments AS lp on d.dealer_id = lp.dealerId
                    WHERE d.country_id = '{country}'"""
    return bigquery.Client(project=GCP_PROJECT_NAME).query(sql_EU_query).to_dataframe()


def get_dealers_blocked(country: str, accountBlocked: int = 90) -> pd.DataFrame:
    sql_US_query = f"""SELECT 
                        id AS dealerId,
                        count(distinct `hash`) AS accountBlocked
                        FROM `abc-car-group.production.users_{country.lower()}`
                        CROSS JOIN UNNEST(changes) as c
                        WHERE DATE(createdAt) >= DATE_SUB(CURRENT_DATE(), INTERVAL {accountBlocked} DAY)
                        AND c.key = 'metaInfo.status'
                        AND c.value = 'blocked'
                        GROUP BY id"""
    return bigquery.Client(project=GCP_PROJECT_NAME).query(sql_US_query).to_dataframe()


def merge_dealers_dataframes(
    eudataframe: pd.DataFrame, usdataframe: pd.DataFrame
) -> pd.DataFrame:
    return pd.merge(eudataframe, usdataframe, on=["dealerId"], how="outer").fillna(0)


def write_to_bucket(data: pd.DataFrame, country: str):
    generated_at = datetime.datetime.utcnow()
    with fs.open(
        GCP_BUCKET_NAME
        + "/"
        + country
        + "/"
        + country
        + "_"
        + "dealers_eligibility_criteria_{}.json".format(
            generated_at.strftime("%Y%m%d_%H%M%S")
        ),
        "w",
    ) as f:
        data.to_json(f, orient="records")
