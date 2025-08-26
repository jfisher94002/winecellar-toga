```sh
# WineCellar – Starter

Minimal skeleton: macOS/iOS Toga app, AWS CDK (Cognito + S3 + HTTP API + presign Lambda),
and CLI tools for login + mock uploads.

## Quick start

```bash
# 1) setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r infra/requirements.txt
npm i -g aws-cdk

# 2) bootstrap + deploy
cd infra/cdk
cdk bootstrap
cdk deploy  # note outputs; copy HTTP API URL & Cognito client id

# 3) create a Cognito user (AWS Console) and confirm it
# 4) get a token
cd ../../
python tools/cognito_login.py --region us-west-2 \
  --user-pool-client-id <APP_CLIENT_ID> \
  --username you@example.com --password 'yourPass' > tokens.json
ACCESS_TOKEN=$(jq -r .access_token tokens.json)

# 5) presign + upload a mock label with OCR text override
python -m tools.mock_upload.cli \
  --api-base https://<http-api-id>.execute-api.us-east-1.amazonaws.com \
  --token "$ACCESS_TOKEN" \
  --image samples/labels/sample.jpg \
  --ocr-text "Chateau Margaux 2016 Appellation Margaux Controlee Bordeaux France"

# 6) run the app (macOS dev)
cd app && pip install -e .
briefcase dev

WineCellar – Starter Project

Minimal skeleton:

macOS/iOS app (Python + Toga via Briefcase)

AWS CDK infra (Cognito + S3 + HTTP API + presign Lambda)

CLI tools for Cognito login & mock label uploads

🔧 Setup
# 1) clone & enter
git clone <your-repo-url> winecellar
cd winecellar

# 2) Python env & deps
python3 -m venv .venv && source .venv/bin/activate
pip install -r infra/requirements.txt

# 3) install AWS CDK (global, once)
npm i -g aws-cdk

# 4) bootstrap AWS account/region (one-time per acct/region)
cd infra/cdk
cdk bootstrap

# 5) deploy backend (Cognito, S3, HTTP API, Lambda)
cdk deploy

# 6) note the outputs printed:
#   - UserPoolId
#   - AppClientId
#   - PhotosBucket
#   - HttpApiUrl

# 7) create a Cognito user in AWS Console (must confirm via email)
# 8) get a JWT access token:
cd ../../tools
python cognito_login.py \
  --region us-west-2 \
  --user-pool-client-id <APP_CLIENT_ID> \
  --username you@example.com \
  --password 'SuperSecret' > ../tokens.json

▶️ Quick Test

Upload a sample label with OCR override (no AI needed yet):

ACCESS_TOKEN=$(jq -r .access_token tokens.json)

python -m tools.mock_upload.cli \
  --api-base https://<http-api-id>.execute-api.us-west-2.amazonaws.com \
  --token "$ACCESS_TOKEN" \
  --image samples/labels/sample.jpg \
  --ocr-text "Chateau Margaux 2016 Appellation Margaux Controlee Bordeaux France"


✅ You should see Uploaded and a key path printed.
Check the S3 bucket → you’ll see the file under your user prefix.

💻 Run the macOS App
cd app
pip install -e .
briefcase dev


You’ll get a basic Toga window with a “Check API” button.
Fill in HTTP_API_BASE and ACCESS_TOKEN in app/src/cellar/app.py for manual testing.

🧹 Teardown

To clean up AWS resources:

cd infra/cdk
cdk destroy


⚠️ This will delete:

Cognito User Pool + App Client

S3 bucket (must be emptied first → aws s3 rm s3://<bucket> --recursive)

API Gateway

Presign Lambda

Optional: if you don’t plan to use CDK again in this account, also remove the bootstrap stack:

cdk bootstrap --destroy

📂 Project Layout
winecellar/
  app/        ← Toga app (UI, local DB, sync client)
  infra/      ← AWS CDK stacks + Lambdas
  tools/      ← Cognito login + mock upload CLIs
  samples/    ← sample label images/text
  README.md

# After cdk deploy, copy ApiUrl (ends with /prod/)
ACCESS_TOKEN=$(jq -r .access_token tokens.json)
API_BASE="<ApiUrl without trailing slash>"   # e.g., https://xyz.execute-api.us-east-1.amazonaws.com/prod

python -m tools.mock_upload.cli \
  --api-base "$API_BASE" \
  --token "$ACCESS_TOKEN" \
  --image samples/labels/sample.jpg \
  --ocr-text "Chateau Margaux 2016 Appellation Margaux Controlee Bordeaux France"

```