dev_project="abc-bi-dev"
dev_service_account="bi-dev-dataflow@abc-bi-dev.iam.gserviceaccount.com"

prod_project="abc-bi-prod"
prod_service_account="bi-prod-dataflow@abc-bi-prod.iam.gserviceaccount.com"


target_bucket_dev="dealer_financing_eligibility"
target_bucket_prod="bi-eligibility-checks"

function_name="financing_eligibility_criteria"
entry_point="start"
runtime="python37"
region="europe-west1"

publish_funtion_to_dev:
	pip freeze > requirements.txt; \
	gcloud functions deploy ${function_name} --region ${region} \
	--entry-point ${entry_point} --runtime ${runtime} --trigger-http \
	--allow-unauthenticated --timeout 540 --memory 512MB \
	--env-vars-file .env.yaml \
	--service-account ${dev_service_account} --project ${dev_project}

	
publish_all_funtion_to_dev:
	pip freeze > requirements.txt; \
	for yaml in *.env.yaml; do \
        echo "Creating cloud function for $${yaml%%.*} endpoint..."; \
        gcloud functions deploy ${function_name}_$${yaml%%.*} --region ${region} \
		--entry-point ${entry_point} --runtime ${runtime} --trigger-http \
		--allow-unauthenticated --timeout 540 --memory 512MB \
		--env-vars-file $$yaml \
		--service-account ${dev_service_account} --project ${dev_project};\
    done; \
    echo "Success!"


publish_funtion_to_prod:
	pip freeze > requirements.txt; \
	gcloud functions deploy ${function_name} --region ${region} \
	--entry-point ${entry_point} --runtime ${runtime} --trigger-http \
	--allow-unauthenticated --timeout 540 --memory 512MB \
	--env-vars-file .env.yaml \
	--service-account ${prod_service_account} --project ${prod_project}
	

publish_all_funtion_to_prod:
	pip freeze > requirements.txt; \
	for yaml in *.env.yaml; do \
        echo "Creating cloud function for $${yaml%%.*} endpoint..."; \
        gcloud functions deploy ${function_name}_$${yaml%%.*} --region ${region} \
		--entry-point ${entry_point} --runtime ${runtime} --trigger-http \
		--allow-unauthenticated --timeout 540 --memory 512MB \
		--env-vars-file $$yaml \
		--service-account ${prod_service_account} --project ${prod_project};\
    done; \
    echo "Success!"
