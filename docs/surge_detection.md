# Simulated hourly patient surge detection

An alert identifies an unusually high observed count relative to expected demand. The count for 13:00–13:59 becomes available at 14:00, when the detector can first alert. This assumes immediate reporting of completed hours. The system cannot anticipate an unforeseen surge before observing it.

The UCL PatientFlow data are synthetic and contain no verified real-world surge labels. Every positive label here represents an injected event. Results describe the simulation, with no evidence of clinical reliability, bed occupancy or shortage prediction.

## Forecasts and chronological boundaries

Expected demand is the hour-of-day training mean. For example, the forecast for 13:00 averages earlier training days' 13:00 counts. The forecast stays unchanged when simulated arrivals are added.

| Fit period | Forecast period | Hours | Purpose |
| --- | --- | ---: | --- |
| March–May | June | 720 | Development |
| March–June | July | 744 | Development |
| March–July | August | 744 | Development |
| March–August | September | 720 | Validation |

The first three months provide the initial history. The 2,208 development forecasts are out of sample. Each month's fitted rates use only earlier months. September uses the original selected forecast and was previously examined for forecasting. Detector thresholds were frozen before generating September simulations. October–December outcomes are excluded from development and evaluation.

## Simulation design

The script uses NumPy's default random generator with seed 1301 for development and 1302 for validation. Each split has 20 scenarios. Every scenario contains the same 12 event designs in randomized order at randomized times. The script reserves at least 12 clear hours between events and at both ends of each scenario, then distributes the remaining hours using sorted random cut points. Events cannot overlap.

| Type | Extra arrivals and duration |
| --- | --- |
| Spike | +1, +3, +6 or +10 for one hour |
| Sustained | +1 for 3 hours, +2 for 6, +3 for 4 or +5 for 8 |
| Gradual | Peak +2 over 4 hours, +3 over 6, +4 over 8 or +6 over 12 |

For a gradual event, the extra count in hour *i* is the peak times *i* divided by duration, rounded up. A peak of two over four hours adds 1, 1, 2 and 2. Each scenario adds 167 arrivals across 55 labelled hours. The same event mix occupies 2.49% of development hours and 7.64% of September hours. This difference affects precision.

The [event log](../reports/surge_events.csv) records unique IDs, start and exclusive end times, type, magnitude, duration and summed original, injected and modified counts. The local hourly copies under `data/simulated/` retain each count, expected demand, simulated label, event ID and detector flags. Each event begins at its start timestamp and ends immediately before its exclusive end. The raw and processed datasets remain separate.

## Alert rules and calibration

A two-sided prediction interval allows unusually low and high counts. A surge detector considers only the high side. For an equal-tail 95% Poisson interval, the upper tail has a nominal probability of 2.5%. Whole-number counts can make the actual tail smaller.

| Detector | Rule | Development candidates | Frozen setting |
| --- | --- | --- | --- |
| Poisson upper bound | Alert when the count exceeds the upper endpoint | 90%, 95%, 99%, 99.8% intervals | 95% |
| Poisson upper tail | Alert when the probability of observing that count or more is at most the threshold | 0.05, 0.025, 0.005, 0.001 | 0.025 |
| Standardized residual | Alert when the positive standardized error reaches the threshold | 2, 2.5, 3, 4, 5 | 2.5 |
| One-sided CUSUM | Alert when accumulated positive evidence reaches the threshold | 3, 4, 5, 6, 8 | 3 |

The Poisson methods use the expected count as the rate. At a zero rate, any positive observed count exceeds the predicted zero. The standardized residual divides observed minus expected arrivals by the square root of the expected count, with a minimum denominator of 0.5 to limit sensitivity near zero. This is a scale adjustment for counts.

CUSUM starts at zero. Each hour it adds the standardized residual minus 0.5, floors the running sum at zero and resets to zero after an alert. This lets moderate increases accumulate over several hours. It runs continuously within each scenario, including between events.

The experimental alert budget was 0.5 per day on both unmodified development data and simulated hours outside events, averaged over scenarios. Among eligible settings, the script maximized the event detection rate, then F1, then preferred fewer outside-event alerts. This budget is a project choice. The [calibration report](../reports/surge_calibration.csv) shows all 18 settings. For example, the 90% Poisson bound caught 75.83% of development events but produced 0.660 outside-event alerts per day. The 95% bound caught 68.75% at 0.351 per day.

## Scoring

Each completed hour can generate one alert per detector. An alert in an injected hour counts as a true positive. An alert outside injected hours counts as a false positive against the simulated labels. A missed injected hour is a false negative. These categories describe the experiment only.

- **Precision** is the fraction of alerts during injected hours. **Recall** is the fraction of injected hours alerted.
- **F1** is the harmonic mean of precision and recall. It rewards a balance between the two.
- **False positive rate** divides alerts outside events by all unlabelled hours. **False alerts per day** divides the same alert count by all calendar days in the scenario.
- **Event detection** requires at least one alert from an hour inside the event. The last hour's alert counts even though it becomes available at the exclusive end. Extra alerts within the same event do not increase the event count.
- **Delay** is time from event start to the first qualifying alert. The minimum is one hour. Missed events are excluded from delay, so delay must be read alongside detection rate.

## Results

Values are means across 20 scenarios. The ± values are sample standard deviations across scenarios, which measure sensitivity to event placement. Each scenario reuses the same underlying month or development period.

| Development detector | Precision | Recall | F1 | False positive rate | Outside alerts/day | Events detected | Delay (h) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Poisson bound and tail | 0.410 | 0.410 | 0.410 | 1.50% | 0.351 | 68.75% | 2.49 |
| Residual | 0.356 | 0.455 | 0.400 | 2.09% | 0.490 | 73.33% | 2.35 |
| CUSUM | 0.399 | 0.428 | 0.413 | 1.64% | 0.384 | 73.75% | 2.46 |

| September detector | Precision | Recall | F1 | False positive rate | Outside alerts/day | Events detected | Delay (h) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Poisson bound and tail | 0.781 ± 0.025 | 0.425 ± 0.051 | 0.550 ± 0.048 | 0.98% ± 0.09 pp | 0.217 ± 0.020 | 66.25% ± 9.55 pp | 2.43 ± 0.42 |
| Residual | 0.654 ± 0.039 | 0.484 ± 0.070 | 0.555 ± 0.060 | 2.09% ± 0.17 pp | 0.463 ± 0.037 | 70.83% ± 9.17 pp | 2.27 ± 0.30 |
| CUSUM | 0.673 ± 0.035 | 0.432 ± 0.055 | 0.525 ± 0.049 | 1.72% ± 0.17 pp | 0.382 ± 0.038 | 73.33% ± 9.21 pp | 2.45 ± 0.32 |

The two frozen Poisson rules flagged exactly the same hours. Their mathematical equivalence follows from matching the upper-tail probability to the interval's upper endpoint. Combining them would duplicate alerts.

### September events detected out of 20 per design

| Type | Extra arrivals or peak | Hours | Poisson | Residual | CUSUM |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spike | 1 | 1 | 0 | 0 | 1 |
| Spike | 3 | 1 | 7 | 11 | 8 |
| Spike | 6 | 1 | 18 | 18 | 13 |
| Spike | 10 | 1 | 20 | 20 | 20 |
| Sustained | 1 | 3 | 0 | 2 | 5 |
| Sustained | 2 | 6 | 16 | 19 | 19 |
| Sustained | 3 | 4 | 17 | 17 | 19 |
| Sustained | 5 | 8 | 20 | 20 | 20 |
| Gradual | 2 | 4 | 5 | 6 | 11 |
| Gradual | 3 | 6 | 16 | 17 | 20 |
| Gradual | 4 | 8 | 20 | 20 | 20 |
| Gradual | 6 | 12 | 20 | 20 | 20 |

### Unmodified September

The Poisson rules each flagged 7 hours (0.233/day), CUSUM flagged 12 (0.400/day) and the residual rule flagged 15 (0.500/day). These are alert frequencies. Unmodified data lack verified labels, so naturally unusual hours cannot be classified as confirmed false alarms.

## Recommendation and limitations

Use the 95% Poisson upper bound as the primary experimental detector. It had the highest precision and fewest outside-event alerts. It also detected 18 of 20 six-arrival spikes. CUSUM is a reasonable alternative when sustained increases matter more. It detected 17 additional events overall, with about five additional outside-event alerts per simulated September. The residual rule had the highest hourly recall and F1 but more than doubled the Poisson alert frequency outside events.

Small increases were difficult for all methods. The simulations prescribe the event frequency, severity and shape. Some hours would have been flagged even without an injection. Repeated placements on the same data cannot establish performance on new months or real hospitals. The reported standard deviations are descriptive, without a confidence guarantee.

## Reproduction and checks

Run `python scripts/surge_detection.py` from the project root. Independent checks reconstructed all 480 injections, recalculated 160 scenario metric rows and verified 1,920 event decisions. Changing future counts left earlier alerts unchanged. The September forecasts and upper bounds matched Phase 12. All 13 generated files reproduced byte for byte and the input hashes remained unchanged.

[Simulation settings](../reports/surge_simulation_config.csv) · [Event log](../reports/surge_events.csv) · [Event decisions](../reports/surge_event_detections.csv) · [Scenario results](../reports/surge_detector_results.csv) · [Summary](../reports/surge_summary.csv) · [Event breakdown](../reports/surge_by_event.csv) · [Unmodified September](../reports/surge_unmodified_september.csv)

[First simulated event](../reports/figures/surge_example.png) · [Detector comparison](../reports/figures/surge_comparison.png) · [Delay and alert frequency](../reports/figures/surge_delay_alerts.png)
