from flask import Flask, render_template, request
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import io
import base64

sns.set(style="whitegrid")
app = Flask(__name__)

# -----------------------
# Load CSVs
# -----------------------
folder_path = r"aircraft_dataset"
csv_files = [f for f in os.listdir(folder_path) if f.endswith('.csv')]

data_list = []
for i, file in enumerate(csv_files, start=1):
    df = pd.read_csv(os.path.join(folder_path, file))
    df['Scenario'] = f'Scenario {i}'
    data_list.append(df)

data = pd.concat(data_list, ignore_index=True)
data['FlightDistance_km'] = data['FTL'] * 100
data['FuelConsumed_kg'] = data['FTF'] * 1000
data['FuelPerKM'] = data['FuelConsumed_kg'] / data['FlightDistance_km']

# -----------------------
# Flask routes
# -----------------------
@app.route("/", methods=["GET", "POST"])
def index():
    scenarios = data['Scenario'].unique()
    selected_scenario = request.form.get("scenario", scenarios[0])
    scenario_data = data[data['Scenario'] == selected_scenario]

    # Top 10 efficient flights
    top_flights = scenario_data.sort_values('FuelPerKM').head(10)
    top_flights_html = top_flights[['FTL', 'FTF', 'FuelPerKM']].to_html(
        classes="table table-striped table-hover", index=False
    )

    # Color-coded bar chart
    plt.figure(figsize=(10,6))
    colors = []
    for i in range(len(top_flights)):
        if i == 0:
            colors.append('#1abc9c')  # green = most efficient
        elif i == len(top_flights) - 1:
            colors.append('#e74c3c')  # red = least efficient
        else:
            colors.append('#3498db')  # blue = others

    ax = sns.barplot(
        x='FuelPerKM', y=top_flights.index, data=top_flights, orient='h', palette=colors
    )

    # Add FuelPerKM values on bars
    for i, v in enumerate(top_flights['FuelPerKM']):
        ax.text(v + 0.05, i, f"{v:.2f}", color='black', va='center', fontweight='bold')

    plt.xlabel("Fuel per km (kg/km)")
    plt.ylabel("Flight Index")
    plt.title(f"Top 10 Fuel Efficiency - {selected_scenario}")

    # Save plot to PNG in memory
    img = io.BytesIO()
    plt.savefig(img, format='png', bbox_inches='tight')
    img.seek(0)
    plot_url = base64.b64encode(img.getvalue()).decode()
    plt.close()

    avg_eff = scenario_data['FuelPerKM'].mean()

    return render_template(
        "index.html",
        scenarios=scenarios,
        selected_scenario=selected_scenario,
        top_flights=top_flights_html,
        plot_url=plot_url,
        avg_eff=avg_eff
    )

if __name__ == "__main__":
    app.run(debug=True)
