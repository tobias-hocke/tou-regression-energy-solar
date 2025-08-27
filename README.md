# tou-regresseion-energy-solar

## 🌍 Project Goal
Accurate forecasting of solar generation is critical for integrating renewables into Germany’s electricity grid. Solar output depends both on **weather conditions** (irradiance) and **installed PV capacity**. Reliable predictions can help grid operators balance supply and demand, reduce reliance on fossil fuels, and support the energy transition.

**Problem Statement:**  
How can we predict hourly solar electricity generation in Germany using weather and capacity-related features, in order to support sustainable energy planning and grid management?

---

## 🧪 Hypothesis
- Higher **global solar irradiance (Globalstrahlung)** combined with greater **installed solar PV capacity** leads to higher net solar electricity generation.  
- Seasonal and daily **time features** (month, hour of day) also explain variation in solar generation.

---

## 📊 Dataset
Data comes from **Fraunhofer ISE – Energy Charts** ([energy-charts.info](https://www.energy-charts.info)).

- **Globalstrahlung (Global Solar Irradiance)**  
  Hourly irradiance data for Germany (2020–2025).

- **Installed Net Capacity**  
  Installed generation capacity by source (incl. solar PV).

- **Public Net Electricity Generation**  
  Hourly electricity generation by source (2020–2025).

### Target Variable
- `solar_generation` → hourly net solar PV electricity generation (MWh).
- -> ** change to capacity factor ** 

### Feature Variables
- `global_radiation` (W/m²).  
- `installed_capacity_solar` (MW).  
- `hour`, `month`, `day_of_year` (derived from timestamp).  
- (Optional later: weather extensions such as temperature, wind).

---

## ✅ Dataset Evaluation
- **Relevance:** Direct link to solar forecasting for energy transition.  
- **Size:** ~52,000 hourly rows across 6 years.  
- **Diversity:** Mix of weather, infrastructure, and time features.  
- **Cleanliness:** Structured CSVs from Fraunhofer ISE.  
- **Ethics:** No personal or sensitive data.  
- **Licensing:** Publicly available, with attribution.

---

## 📂 Repository Structure
energy-solar-regression/
├── README.md
├── data/
│ ├── raw/ # Fraunhofer CSVs
│ └── processed/ # Cleaned + merged data
├── notebooks/
│ ├── 01-exploration.ipynb
│ └── 02-preprocessing.ipynb
├── src/
│ └── utils.py
├── outputs/
│ ├── figures/
│ └── reports/
└── requirements.txt


---

## 🔒 Ethical Considerations
- Model predictions must not be interpreted as deterministic values.  
- Aggregating irradiance across Germany ignores regional variation — a simplification that should be documented.  
- Transparency: All preprocessing, assumptions, and limitations will be published.
