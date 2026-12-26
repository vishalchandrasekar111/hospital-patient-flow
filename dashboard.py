"""Six research views backed by the project's published validation reports."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard_data import history, intervals, report, simulate_event


NAVY, TEAL, GOLD, SLATE = "#12324B", "#007D79", "#C06A27", "#71899A"
METHODS = {
    "adaptive_poisson": "Adaptive Poisson", "fixed_poisson": "Fixed Poisson",
    "empirical": "Empirical", "conformal_style": "Conformal-style",
    "training_mean": "Training mean", "hour_of_day": "Hour of day",
    "top_down": "Top-down", "top_down_7day": "Top-down · seven-day mean",
    "poisson": "Poisson regression", "poisson_reconciled": "Reconciled Poisson",
}


def cards(*items):
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.metric(label, value)


def chart(fig, height=320, title=None, unit="Arrivals"):
    fig.update_layout(
        height=height, font=dict(family="Arial, sans-serif", color=NAVY, size=13),
        colorway=[TEAL, NAVY, GOLD, SLATE], plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=12, r=18, t=78 if title and len(fig.data) > 1 else 48 if title else 18, b=12),
        legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
        hovermode="x unified", yaxis_title=unit,
    )
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=16), x=0.02, y=0.96))
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(gridcolor="#E5EDF2", zerolinecolor="#DAE4ED", automargin=True)
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False, "scrollZoom": False,
                                                          "displayModeBar": "hover"})


def line(fig, x, y, name, color=TEAL, dash="solid"):
    fig.add_scatter(x=x, y=y, name=name, mode="lines", line=dict(color=color, width=2.4, dash=dash),
                    hovertemplate="%{y:.2f}<extra></extra>")


def bars(labels, values, name, color=TEAL):
    return go.Figure(go.Bar(x=labels, y=values, name=name, marker_color=color,
                            hovertemplate="%{y:,.2f}<extra></extra>"))


def table(data, percentages=()):
    frame = data.copy()
    for col in percentages:
        frame[col] = frame[col].map(lambda x: f"{x:.2%}" if pd.notna(x) else "—")
    frame.columns = [str(c).replace("_", " ").title() for c in frame.columns]
    st.dataframe(frame, hide_index=True, width="stretch", height=min(500, 38 + 35 * len(frame)))


def horizon():
    return st.radio("Forecast horizon", ["Daily", "Hourly"], horizontal=True).lower()


def level():
    return st.select_slider("Nominal coverage", options=[80, 90, 95], value=90,
                            format_func=lambda n: f"{n}%")


def choose_time(index, period, default=0):
    date = st.selectbox("September date", list(index.normalize().unique()), index=default,
                        format_func=lambda x: x.strftime("%a, %d %b %Y"))
    if period == "daily":
        return date
    hour = st.selectbox("Hour starting", list(range(24)), index=12, format_func=lambda h: f"{h:02d}:00")
    return date + pd.Timedelta(hours=hour)


def interval_chart(data, nominal, reference=None):
    fig = go.Figure()
    fig.add_scatter(x=data.index, y=data.lower, mode="lines", line=dict(width=0), showlegend=False,
                    name="Lower", hovertemplate="%{y}<extra></extra>")
    fig.add_scatter(x=data.index, y=data.upper, mode="lines", line=dict(width=0), fill="tonexty",
                    fillcolor="rgba(0, 151, 145, .17)", name=f"{nominal}% interval",
                    hovertemplate="%{y}<extra></extra>")
    if reference is not None:
        line(fig, reference.index, reference.point, "Training mean", SLATE, "dot")
    line(fig, data.index, data.point, "Expected")
    fig.add_scatter(x=data.index, y=data.actual, mode="markers", name="Observed",
                    marker=dict(color=NAVY, size=7), hovertemplate="%{y}<extra></extra>")
    chart(fig, 355)


def overview():
    means, specialties, validation_count = history()
    daily = intervals("daily", "total", 90)
    hourly = intervals("hourly", "total", 90)
    st.caption("Historical observations · March–September 2031")
    cards(("Training arrivals", f"{specialties.sum():,}"), ("September arrivals", f"{validation_count:,}"),
          ("Training daily mean", f"{means.sum():.2f}"),
          ("Training hourly mean", f"{means.mean():.2f}"))
    st.subheader("Expected arrivals")
    left, right = st.columns(2)
    with left:
        day = choose_time(daily.index, "daily")
        st.metric("Daily forecast · previous seven days", f"{daily.loc[day, 'point']:.2f}")
    with right:
        hour = st.selectbox("Hour starting", list(range(24)), index=12, format_func=lambda h: f"{h:02d}:00")
        st.metric("Hourly forecast · hour-of-day mean", f"{hourly.loc[day + pd.Timedelta(hours=hour), 'point']:.2f}")
    st.subheader("Training demand")
    left, right = st.columns(2)
    with left:
        fig = bars(means.index, means, "Mean arrivals")
        fig.update_xaxes(dtick=3, tickformat="02d")
        chart(fig, 300, "Mean arrivals by hour")
    with right:
        chart(bars(specialties.index, specialties, "Training arrivals", NAVY), 300, "Arrivals by specialty")
    with st.expander("Selected research methods"):
        st.write("Daily totals use the previous seven completed days. Hourly totals use the training clock-hour mean. "
                 "Daily specialty estimates use training means. Hourly specialty estimates use training shares.")
        st.write("Adaptive Poisson intervals use each forecast as the expected count. The surge rule flags a "
                 "completed hour above the 95% upper bound. All injected events are simulated.")


def arrivals():
    st.caption("September validation · Forecasts use only information available before the target period.")
    a, b, c = st.columns(3)
    with a:
        period = horizon()
    with b:
        nominal = level()
    data = intervals(period, "total", nominal)
    with c:
        timestamp = choose_time(data.index, period)
    row = data.loc[timestamp]
    cards(("Expected arrivals", f"{row.point:.2f}"), ("Observed arrivals", str(int(row.actual))),
          (f"{nominal}% interval", f"{row.lower}–{row.upper}"), ("Absolute error", f"{abs(row.point-row.actual):.2f}"))
    if period == "daily":
        st.subheader("Daily totals · seven-day moving average")
        st.caption("The forecast averages the seven completed days before each date.")
        reference = intervals("daily", "total", nominal, "fixed_poisson")
        interval_chart(data, nominal, reference)
        st.caption(f"Fixed training mean {reference.point.iloc[0]:.2f} · "
                   f"{nominal}% reference interval {reference.lower.iloc[0]}–{reference.upper.iloc[0]}")
    else:
        st.subheader("Hourly totals · hour-of-day mean")
        st.caption("Each forecast uses the March–August mean for that clock hour. The selected date shows all 24 hours.")
        interval_chart(data.loc[timestamp.strftime("%Y-%m-%d")], nominal)
        st.subheader("LightGBM challenger · matched training sample")
        st.caption("Both models below used 4,248 training hours. The chart uses the full 4,416-hour reference.")
        table(report("hourly_selected_validation")[["candidate", "mae", "rmse", "wape"]], ["wape"])


def specialty():
    st.caption("September validation · Each horizon is fitted separately. Summing 24 hourly forecasts can differ from the daily forecast.")
    predictions = report("specialty_validation_predictions")
    a, b, c = st.columns(3)
    with a:
        period = horizon()
    data = predictions.loc[predictions.period == period]
    with b:
        timestamp = choose_time(pd.DatetimeIndex(data.timestamp.unique()).sort_values(), period)
    with c:
        methods = data.method.unique().tolist()
        method = st.selectbox("Forecast method", methods, index=methods.index("top_down" if period == "hourly" else "training_mean"),
                              format_func=METHODS.get)
    names = data.specialty.unique().tolist()
    selected = st.multiselect("Specialties", names, default=names)
    if not selected:
        st.info("Select at least one specialty to compare forecasts.")
        return
    at_time = data.loc[data.timestamp == timestamp]
    full = at_time.loc[at_time.method == method]
    shown = full.loc[full.specialty.isin(selected)]
    total = full.total_reference.iloc[0]
    gap = full.predicted.sum() - total
    cards(("Selected expected", f"{shown.predicted.sum():.2f}"), ("Selected observed", f"{shown.actual.sum():.0f}"),
          ("All-specialty reference", f"{total:.2f}"), ("All-specialty gap", f"{gap:+.3f}" if abs(gap) > 1e-9 else "0.000"))
    left, right = st.columns(2)
    with left:
        fig = bars(shown.specialty, shown.predicted, "Expected")
        fig.add_bar(x=shown.specialty, y=shown.actual, name="Observed", marker_color=NAVY)
        fig.update_layout(barmode="group")
        chart(fig, title="Demand by specialty", height=345)
    with right:
        bottom = "hour_of_day" if period == "hourly" else "training_mean"
        fig = go.Figure()
        for key, label in [(bottom, "Bottom-up"), ("top_down", "Top-down")]:
            rows = at_time.loc[(at_time.method == key) & at_time.specialty.isin(selected)]
            fig.add_bar(x=rows.specialty, y=rows.predicted, name=label)
        fig.update_layout(barmode="group")
        chart(fig, title="Allocation comparison", height=345)
    st.caption("Bottom-up adds separate specialty forecasts. Top-down allocates the total using training shares. "
               "The gap includes all five categories, even when filtered. Reconciled Poisson rescales the separate predictions to match the reference.")
    if period == "daily":
        st.caption("Daily training means equal the fixed top-down allocation. Choose Top-down · seven-day mean to match the rolling total.")
    else:
        st.caption("Hourly top-down uses the selected hour-of-day total and training specialty proportions.")
    st.subheader("Reconciliation across September")
    gaps = report("specialty_reconciliation")
    table(gaps.loc[gaps.period == period].drop(columns="period").replace({"method": METHODS}).round(4))


def uncertainty():
    st.caption("September validation · Coverage measures how often observed counts fall between the inclusive bounds.")
    a, b, c, d = st.columns(4)
    with a:
        period = horizon()
    with b:
        names = report("specialty_training_summary").specialty.tolist()
        series = st.selectbox("Series", ["total"] + names, format_func=lambda x: "Total arrivals" if x == "total" else x)
    with c:
        nominal = level()
    with d:
        options = ["adaptive_poisson", "empirical", "conformal_style"]
        if period == "daily" and series == "total":
            options.append("fixed_poisson")
        method = st.selectbox("Interval method", options, format_func=METHODS.get)
    scores = report("adaptive_interval_metrics")
    rows = scores.loc[(scores.period == period) & (scores.series == series) & (scores.level_pct == nominal)]
    row = rows.loc[rows.method == method].iloc[0]
    cards(("Observed coverage", f"{row.coverage_pct:.2f}%"), ("Mean width", f"{row.mean_width:.2f}"),
          ("Mean interval score", f"{row.mean_interval_score:.2f}"),
          ("Misses · below / above", f"{row.lower_misses} / {row.upper_misses}"))
    if series != "total":
        sparse = report("specialty_training_summary").set_index("specialty")
        zeros = sparse.loc[series, period + "_zero_pct"]
        st.info(f"{zeros:.1f}% of training periods had zero arrivals. High coverage can hide missed positive counts.")
    if row.gap_pp > 5:
        st.warning(f"Coverage exceeded the target by {row.gap_pp:.1f} percentage points. Check for conservative bounds.")
    elif row.gap_pp < 0:
        st.warning(f"Coverage fell {abs(row.gap_pp):.1f} percentage points below the target.")
    data = intervals(period, series, nominal, method)
    if period == "hourly":
        day = choose_time(data.index, "daily")
        data = data.loc[day.strftime("%Y-%m-%d")]
    interval_chart(data, nominal)
    st.subheader("Interval comparison · full month")
    table(rows[["method", "coverage_pct", "gap_pp", "mean_width", "mean_interval_score",
                "lower_misses", "upper_misses"]].replace({"method": METHODS}).round(3))
    st.caption("Lower scores reward narrower intervals and penalize missed counts. Empirical and conformal-style methods use June–August errors. "
               "Time dependence limits coverage guarantees. Specialty bounds are individual ranges.")


def surge():
    st.caption("Simulated event · September 2031. Alerts appear only after an observed hour closes.")
    source = intervals("hourly", "total", 95)
    frozen = report("surge_calibration")
    frozen = frozen.loc[frozen.selected].set_index("method")
    a, b, c = st.columns(3)
    with a:
        method = st.selectbox("Detector", ["Poisson bound", "CUSUM", "Residual"],
                              format_func=lambda x: {"Poisson bound": "Adaptive Poisson upper bound",
                                                    "CUSUM": "One-sided CUSUM", "Residual": "Standardized residual"}[x])
        kind = st.selectbox("Simulated event type", ["Sudden", "Sustained", "Gradual"])
    with b:
        magnitude = st.slider("Extra arrivals · peak" if kind == "Gradual" else "Extra arrivals per hour",
                              1, 15, 6)
        duration = 1 if kind == "Sudden" else st.slider("Duration in hours", 2, 24, 6)
        if kind == "Sudden":
            st.caption("Sudden spikes last one hour.")
    with c:
        start = choose_time(source.index, "hourly", default=2)
    threshold = frozen.loc[method, "threshold"]
    stop = start + pd.Timedelta(hours=duration)
    if stop > source.index[-1] + pd.Timedelta(hours=1):
        st.warning("This event would extend past September. Choose an earlier start or a shorter duration.")
        return
    data = simulate_event(source, start, kind, magnitude, duration, method, threshold)
    event = data.loc[data.injected > 0]
    hits = event.loc[event.alert]
    first = hits.index[0] + pd.Timedelta(hours=1) if not hits.empty else None
    delay = (first - start) / pd.Timedelta(hours=1) if first is not None else None
    cards(("Injected arrivals", str(event.injected.sum())), ("Alerts during event", str(len(hits))),
          ("First event alert", first.strftime("%d %b %H:%M") if first is not None else "None"),
          ("Detection delay", f"{delay:.0f} h" if delay is not None else "Missed"))
    rule = {"Poisson bound": f"Count above the adaptive {threshold:.0%} upper bound",
            "CUSUM": f"Cumulative score ≥ {threshold:g} · allowance 0.5 · reset after alert",
            "Residual": f"Standardized residual ≥ {threshold:g} · minimum scale 0.5"}[method]
    st.caption(f"Frozen rule · {rule}. The shaded region marks the injected event. Alert markers use the hour-end time.")
    window = data.loc[start - pd.Timedelta(hours=8):stop + pd.Timedelta(hours=7)]
    fig = go.Figure()
    fig.add_vrect(x0=start, x1=stop, fillcolor="#F6C875", opacity=0.23, line_width=0)
    line(fig, window.index, window.actual, "Original", SLATE)
    line(fig, window.index, window.modified, "Simulated", NAVY)
    line(fig, window.index, window.point, "Expected")
    fig.add_bar(x=window.index, y=window.injected, name="Injected", marker_color="#E7A862", opacity=0.55)
    if method == "Poisson bound":
        line(fig, window.index, window.upper, "Upper bound", GOLD, "dash")
    elif method == "Residual":
        cutoff = window.point + threshold * window.point.clip(lower=0.25).pow(0.5)
        line(fig, window.index, cutoff, "Residual cutoff", GOLD, "dash")
    flagged = window[window.alert]
    fig.add_scatter(x=flagged.index + pd.Timedelta(hours=1), y=flagged.modified, mode="markers",
                    marker=dict(color="#B33920", size=11, symbol="diamond"), name="Alert at close")
    chart(fig, height=380)
    if method == "CUSUM":
        st.caption("CUSUM uses prior evidence, so its threshold is a cumulative score rather than a fixed hourly count.")
    with st.expander("Hourly simulation and alert details"):
        detail = window.reset_index().rename(columns={"timestamp": "hour_start", "point": "expected"})
        detail["alert_time"] = (detail.hour_start + pd.Timedelta(hours=1)).where(detail.alert)
        table(detail.round(3))
    st.subheader("Frozen detector evaluation")
    st.caption("Twenty seeded September simulations from Phase 13. These metrics are separate from your custom event.")
    scores = report("surge_summary")
    row = scores.loc[(scores.split == "validation") & (scores.method == method)].iloc[0]
    cards(("Precision", f"{row.precision_mean:.1%}"), ("Recall", f"{row.recall_mean:.1%}"),
          ("F1", f"{row.f1_mean:.3f}"), ("Events detected", f"{row.event_rate_mean:.1%}"))
    st.caption(f"Mean outside-event alerts per day {row.false_alerts_per_day_mean:.3f} · "
               f"mean delay on detected events {row.delay_hours_mean:.2f} h. "
               f"Unmodified September had {data.original_alert.sum()} alerts with no verified surge labels.")


def final_test():
    st.caption("October–December 2031 · Final test · Synthetic observations")
    st.info("Daily total errors and fixed intervals were previously examined. Hourly and specialty scores are new. "
            "The full-period exploratory analysis included these months. September was used repeatedly for validation.")
    view = st.radio("Final evaluation", ["Forecasts", "Intervals", "Simulated surges"], horizontal=True)
    if view == "Forecasts":
        data = report("final_forecast_metrics")
        a, b, c = st.columns(3)
        with a:
            period = horizon()
        with b:
            month = st.selectbox("Test period", data.month.unique(), format_func=str.capitalize)
        with c:
            series = st.selectbox("Series", ["total", "specialties_pooled", *report("specialty_training_summary").specialty],
                                  format_func=lambda x: x.replace("_", " ").capitalize())
        rows = data.loc[(data.period == period) & (data.month == month) & (data.series == series)]
        names = {**METHODS, "moving_avg_7": "Seven-day mean", "train_mean": "Training mean",
                 "specialty_mean": "Specialty mean", "hour_of_day_matched": "Hour of day · matched",
                 "lightgbm": "LightGBM · matched"}
        rows = rows.replace({"method": names})
        chart(bars(rows.method, rows.mae, "MAE"), height=270, unit="MAE")
        table(rows[["method", "n", "arrivals", "mae", "rmse", "wape"]].round(6), ["wape"])
        st.caption("The matched comparison uses 4,248 training hours. The selected hourly mean uses all 4,416. "
                   "Pooled errors average specialty-period pairs. Each daily forecast uses only completed days.")
    elif view == "Intervals":
        data = report("final_interval_metrics")
        a, b, c = st.columns(3)
        with a:
            period = horizon()
        with b:
            nominal = level()
        with c:
            series = st.selectbox("Series", ["total", "specialties_pooled", *report("specialty_training_summary").specialty],
                                  format_func=lambda x: x.replace("_", " ").capitalize())
        rows = data.loc[(data.period == period) & (data.series == series) & (data.level_pct == nominal)]
        rows = rows.replace({"method": METHODS})
        chart(bars(rows.method, rows.coverage_pct, "Coverage").add_hline(
            y=nominal, line_dash="dot", line_color=GOLD, annotation_text="Nominal"),
            height=270, unit="Coverage (%)")
        table(rows.drop(columns=["period", "series"]).round(3))
        st.caption("Coverage uses inclusive bounds. Gap is observed minus nominal coverage in percentage points. "
                   "Pooled coverage counts individual specialty intervals. Sparse counts can produce high coverage even when positive counts are missed.")
    else:
        st.subheader("Simulated test events")
        st.caption("Averages across 20 scenarios. Alerts follow hour close. Delay is measured in hours for detected events only.")
        scores = report("final_surge_summary")
        fig = go.Figure()
        for metric in ["precision", "recall", "f1", "event_rate"]:
            fig.add_bar(x=scores.method, y=scores[metric + "_mean"], name=metric.replace("_", " ").title(),
                        error_y=dict(type="data", array=scores[metric + "_std"]))
        fig.update_layout(barmode="group")
        chart(fig, unit="Rate")
        table(scores[["method", "precision_mean", "recall_mean", "f1_mean", "event_rate_mean",
                      "delay_hours_mean", "false_alerts_per_day_mean"]].round(4))
        st.subheader("Unmodified observations")
        st.caption("These alerts have no verified surge labels. The two Poisson rules produce the same alerts.")
        table(report("final_surge_unmodified").round(4))


def performance():
    section = st.radio("Compare", ["Initial ML", "Cross-validation", "Specialties", "Surge detection", "Final test"], horizontal=True)
    if section == "Final test":
        final_test()
        return
    st.caption("Research comparisons · September validation and June–August expanding folds")
    if section == "Initial ML":
        data = report("hourly_ml_results")
        models = data.loc[data.group != "reference"]
        metric = st.selectbox("Validation metric", ["MAE", "RMSE", "WAPE"])
        key = "valid_" + metric.lower()
        fig = go.Figure()
        for name, rows in models.groupby("model"):
            rows = rows.sort_values("group")
            fig.add_scatter(x=rows.group, y=rows[key], mode="lines+markers", name=name)
        ref = data.loc[data.model == "Hour of day (full)", key].iloc[0]
        fig.add_hline(y=ref, line_dash="dot", line_color=GOLD, annotation_text="Hour-of-day reference")
        fig.update_xaxes(type="category")
        chart(fig, unit=metric)
        st.caption("A · calendar and cyclical (7)   /   B · add lags (13)   /   C · add rolling statistics (20)")
        table(models[["model", "group", "features", "train_mae", "valid_mae", "valid_rmse", "valid_wape",
                      "mae_improvement_vs_full_pct"]].round(6), ["valid_wape"])
    elif section == "Cross-validation":
        scores = report("hourly_cv_summary")
        folds = report("hourly_cv_folds")
        st.write("The hour-of-day mean was selected for simplicity and stable performance. "
                 "LightGBM had a small cross-validation advantage, but the matched baseline had lower September MAE and RMSE.")
        table(report("hourly_selected_validation")[["candidate", "mae", "rmse", "wape"]], ["wape"])
        candidates = st.multiselect("Compare monthly folds", scores.candidate.tolist(), default=scores.candidate.head(3).tolist())
        if candidates:
            fig = go.Figure()
            for name in candidates:
                rows = folds.loc[folds.candidate == name]
                fig.add_scatter(x=rows.fold, y=rows.mae, name=name, mode="lines+markers")
            chart(fig, unit="MAE")
        else:
            st.info("Select candidates to compare monthly errors.")
        st.subheader("All configurations · ranked by mean MAE")
        table(scores.round(6), ["mean_wape"])
        with st.expander("Fold results and hyperparameters"):
            table(folds[["candidate", "fold", "train_hours", "valid_hours", "mae", "rmse", "wape"]], ["wape"])
            table(report("hourly_cv_configs"))
    elif section == "Specialties":
        period = horizon()
        scores = report("specialty_metrics")
        rows = scores.loc[scores.period == period]
        series = st.selectbox("Series", ["pooled", "total"] + report("specialty_training_summary").specialty.tolist())
        rows = rows.loc[rows.specialty == series].sort_values("mae")
        chart(bars(rows.method.map(METHODS), rows.mae, "MAE"), unit="MAE")
        table(rows[["method", "arrivals", "mae", "rmse", "wape"]].replace({"method": METHODS}).round(6), ["wape"])
        st.caption("Pooled error averages specialty-period pairs. Total error sums specialties first. Sparse counts can produce WAPE above 100%.")
    else:
        st.caption("Simulated September · Mean across 20 scenarios. The two Poisson rules flag the same hours.")
        scores = report("surge_summary").query("split == 'validation'")
        fig = go.Figure()
        for metric in ["precision", "recall", "f1", "event_rate"]:
            fig.add_bar(x=scores.method, y=scores[metric + "_mean"], name=metric.replace("_", " ").title(),
                        error_y=dict(type="data", array=scores[metric + "_std"]))
        fig.update_layout(barmode="group")
        chart(fig, unit="Rate")
        table(scores[["method", "precision_mean", "recall_mean", "f1_mean", "event_rate_mean",
                      "false_alerts_per_day_mean", "delay_hours_mean"]].round(4))
        kind = st.selectbox("Simulated event type", ["spike", "sustained", "gradual"])
        breakdown = report("surge_by_event").query("split == 'validation' and type == @kind")
        table(breakdown.drop(columns=["split", "type"]).round(4), ["event_rate"])
