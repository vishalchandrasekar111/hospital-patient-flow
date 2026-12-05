# Hospital Patient-Flow Forecasting

Machine Learning project on hospital patient-flow forecasting, unexpected surge investigation and uncertainty-aware predictions.

## Status
Work in progress. Currently at the data inspection stage.

## Data
- Source: UCL PatientFlow synthetic dataset (https://github.com/UCL-CORU/patientflow)
- The data is SYNTHETIC. All results in this project describe synthetic data, not real hospital data.
- Dates are fictional (year 2031).
- Data files are not stored in this repository. Download them from the source above.

## Research focus
1. Patient arrival forecasting (baselines first, then ML models)
2. Investigating unexpected demand surges
3. Uncertainty-aware prediction intervals

## Known limitations
- No ward capacity or occupancy data, so ward-level shortage prediction is out of scope.
- Synthetic daily arrivals may not contain real surges. This is being tested.
- UCL PatientFlow already provides probabilistic bed-demand forecasting, so no novelty is claimed.

## Setup (Windows CMD)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt