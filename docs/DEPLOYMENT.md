# Deploy the app for free

[Streamlit Community Cloud](https://share.streamlit.io) runs the app straight from
this GitHub repository.

## Before you start

These must be on the `main` branch:

- `streamlit_app.py`
- `portfolio_analyzer.py`
- `requirements.txt`
- `.streamlit/config.toml`

The app needs no passwords or API keys.

## 1. Make the repository public

On GitHub: **Settings > General > Danger Zone > Change visibility > Public**.

This lets anyone see the code and its history. To keep the code private, skip this
step and use **Share > Make this app public** in the deployed app instead.

## 2. Create the app

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and allow access.
2. Click **Create app**, then **Yup, I have an app**.
3. Fill in the form:
   - **Repository:** `Niraj151361/portfolio-analyzer`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
   - **App URL:** a short name you like
4. Open **Advanced settings**, choose Python **3.13** and click **Save**.
5. Click **Deploy** and wait a few minutes.

## 3. Check and share it

1. Open the address in a private browser window. It should load without a sign-in.
2. Click **Run analysis** and check that the results appear.
3. Add the address to the `README.md` (see the comment near the top) and to the
   **About** box on the repository's main page.

## Good to know

- Changes pushed to `main` appear in the app automatically.
- The app sleeps after 12 hours without visitors. Anyone can wake it with one click.
- If something breaks, open the app and click **Manage app** to see the logs.
- Yahoo Finance sometimes limits requests from cloud servers. The app reuses prices
  for an hour to reduce this. If "No price data" appears for valid tickers, try later.
