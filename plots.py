"""AAI/CPE/EE 551 Smart Parking — visual comparison of forecast hours."""

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter
import pandas as pd


def plot_forecast(forecast: pd.DataFrame, label: str) -> Figure:
    """Plot hourly utilization and highlight the earliest busiest hour."""
    busiest = forecast.predicted_utilization.idxmax()
    colors = ["#cd6741" if index == busiest else "#2a6580" for index in forecast.index]
    figure, axis = plt.subplots(figsize=(9, 3.8), layout="constrained")
    axis.bar(forecast.hour, forecast.predicted_utilization, color=colors)
    axis.set(title=f"Expected utilization · {label}", xlabel="Hour of day (local)",
             ylabel="Share of capacity", ylim=(0, 1), xticks=forecast.hour)
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axis.grid(axis="y", alpha=0.25)
    axis.set_axisbelow(True)
    return figure
