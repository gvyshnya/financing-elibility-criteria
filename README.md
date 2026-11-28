# Overview

This repo contains the code of Google Cloud function and supplimentary utilities to score dealer financing eligibility online.

# Dealer Financing Elegibility Criteria

The Cloud function reads from the Dealer data of a selected country, retrieving information of predefine selection criteria, exporting it to a GQL endpoint file, using Python.

  - The Criteria is provided by a config file.
  - Data merging from US Dealers(blocked times) and EU Dealers(Payments Info) GCP Projects Tables.
  - Authentication Token and Upload Endpoint URL are also configured as ENV variables.

## Requirements

1. **GCP Cloud SDK**: Provides CLI tools and client libraries for interacting
with GCP components. [Download](https://cloud.google.com/sdk/)
2. **GCP Account**: With _Developer_ access on the required Project(s).
3. **Python 3.7+**: [Download](https://www.python.org/downloads/). Also, we recommend the usage of Virtual Environments for
managing project's packages. [Here](https://docs.python-guide.org/dev/virtualenvs/)
is a guide on working with virtual envs. 
4. **Bash environment**: If you're using Windows, you can activate the Windows
Subsystem for Linux (WSL) and have a Linux environment, version 2. Follow
[this](https://docs.microsoft.com/en-us/windows/wsl/about) tutorial to get it
running.
5. **.env.yaml**: With `URL` paths for the GraphQL Authentication and Uploading Endpoints.
6. **makefile**: Edit the Credentials for deployment the Name for the Function.

### Deployment using Makefile

To create/update google cloud function  in dev:
```
make publish_function_to_dev
```

To create/update google cloud function in prod:
```
make publish_function_to_prod
```


# Scheduler!

  - GCP Scheduler can run the Function at any desired given time like [`0 9,12,15,18 * * *`](https://crontab.guru/#0_9,12,15,18_*_*_*) GMT.
  - The execution duration time of the Function is around 15 seconds.


### Trigger Estructure:
```
{"country":"CL"}
```

### config.file py Predefine Estructure:
```
CONFIG = {
    "CL": {
        "unjustCarRejectionDays": 90,
        "accountBlockedDays": 180,
        "paymentDelayedDays": 90,
        "paymentDelayedThreshold": 7,
    }
}
```