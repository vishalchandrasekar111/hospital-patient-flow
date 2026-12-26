# Streamlit Community Cloud preparation

The dashboard is suitable for a report-backed deployment after a Linux smoke test and a licensing review. The local Windows environment has been verified. No public deployment has been performed.

## Data and licensing

The repository excludes `data/`. The application can display the saved reports without downloading the original data. On Overview, select **Use saved training aggregates instead of the local dataset** when the raw CSV is absent. The resulting overview uses the 24 training totals, specialty training summary and September validation counts. Forecast and simulation views use the published reports. No model fitting, credentials or external API are required.

The [UCL-CORU PatientFlow repository](https://github.com/UCL-CORU/patientflow) identifies an MIT license. The reference checkout's [LICENSE.md](https://github.com/UCL-CORU/patientflow/blob/main/LICENSE.md) credits Zella King, 2024. Confirm that the intended use and redistribution of the synthetic dataset and derived reports are covered. Preserve required notices for any upstream material distributed. Review the project's own licensing before publishing. Keep the original source file, processed data, local environments and simulated copies outside Git.

## Preflight

1. Use a clean checkout of the approved revision. Verify `app.py`, both dashboard modules, the imported scripts, `requirements.txt`, `.streamlit/config.toml` and all report CSVs. Check that `git ls-files data` is empty.
2. Test with a supported Cloud Python version, starting with Python 3.12. The local environment uses 3.10.11. Verify the pinned packages on Linux. LightGBM may require the OpenMP runtime `libgomp1` if the full research pipeline is imported. Add a root `packages.txt` only if needed. See [Cloud dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).
3. In the clean checkout, run `python -m pip install -r requirements.txt`, `python -m pip check` and `python -m streamlit run app.py`. Test the aggregate fallback, all six pages, the simulation and the final test filters. For full reproduction use the [local instructions](final_evaluation.md#reproduction) with the raw CSV.
4. For a future deployment branch, remove the local-only `server.address = "127.0.0.1"` setting from the Streamlit configuration so the hosted runtime controls binding. Keep the theme and usage-statistics preference. See [file organization](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).
5. After explicit publication approval, use [Community Cloud deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) to select the approved GitHub branch, entry point `app.py` and tested Python version. Review visibility before launch. Check the hosted page against the final reports and verify that the research notice and retrospective alert timing are visible.

The hosted version should remain a synthetic research demonstration. The data and simulations provide no clinical validation or bed-capacity information.
