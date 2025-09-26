import streamlit as st
import requests
import pandas as pd
import os
from datetime import datetime, timedelta
from collections import Counter

# Injecter du CSS simplifié pour un tableau large et clair
st.markdown("""
    <style>
    /* Style général */
    body {
        font-family: Arial, sans-serif;
        background-color: #ffffff;
        color: #333333;
    }
    .stApp {
        background-color: #ffffff;
    }
    h1 {
        font-size: 2em;
        font-weight: bold;
        text-align: center;
        margin-bottom: 1em;
    }
    h2 {
        font-size: 1.2em;
        font-weight: bold;
        margin-top: 1em;
    }
    /* Style pour le bouton */
    .stButton>button {
        background-color: #0288d1;
        color: white;
        border-radius: 5px;
        padding: 8px 16px;
        font-size: 1em;
        border: none;
    }
    .stButton>button:hover {
        background-color: #01579b;
    }
    /* Style pour le tableau */
    .stDataFrame {
        width: 100%;
        max-width: 1200px;
        margin: 0 auto;
    }
    .stDataFrame table {
        width: 100%;
        border-collapse: collapse;
    }
    .stDataFrame th, .stDataFrame td {
        padding: 12px;
        text-align: center;
        border: 1px solid #dddddd;
        font-size: 1em;
    }
    .stDataFrame th {
        background-color: #f5f5f5;
        font-weight: bold;
    }
    .stDataFrame td {
        background-color: #ffffff;
    }
    .green { background-color: #4caf50 !important; color: white; }
    .orange { background-color: #ff9800 !important; color: white; }
    .red { background-color: #f44336 !important; color: white; }
    </style>
""", unsafe_allow_html=True)

# Titre de l'application
st.title("Prévisions Météo Parapente")

# Description
st.markdown("Prévisions météo pour Aiguebelette, Dent du Chat, Le Revard et Le Sapenay (16h-19h) sur 5 jours.")

# Points géographiques
locations = [
    {'name': 'Aiguebelette', 'lat': 45.6019, 'lon': 5.8073},
    {'name': 'Dent du Chat', 'lat': 45.663, 'lon': 5.821},
    {'name': 'Le Revard', 'lat': 45.682, 'lon': 5.974},
    {'name': 'Le Sapenay', 'lat': 45.822, 'lon': 5.867}
]

# Dates pour les 5 prochains jours
today = datetime.now()
dates = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(1, 6)]

# Dictionnaire pour mapper les jours de la semaine
jours_semaine = {
    0: 'Lundi', 1: 'Mardi', 2: 'Mercredi', 3: 'Jeudi',
    4: 'Vendredi', 5: 'Samedi', 6: 'Dimanche'
}

# Conversion de la direction du vent en points cardinaux
def convert_wind_direction(degree):
    if 348.75 <= degree < 11.25 or 0 <= degree < 22.5:
        return "N"
    elif 22.5 <= degree < 67.5:
        return "N/E"
    elif 67.5 <= degree < 112.5:
        return "E"
    elif 112.5 <= degree < 157.5:
        return "S/E"
    elif 157.5 <= degree < 202.5:
        return "S"
    elif 202.5 <= degree < 247.5:
        return "S/O"
    elif 247.5 <= degree < 292.5:
        return "O"
    elif 292.5 <= degree < 348.75:
        return "N/O"
    else:
        return "N"

# Fonction pour obtenir le jour de la semaine
def get_day_of_week(date_str):
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    return jours_semaine[date_obj.weekday()]

# Fonction pour récupérer et agréger les données
def get_weather_data_for_location(lat, lon, api_key, dates, location_name, start_hour=16, end_hour=19):
    url = f"https://my.meteoblue.com/packages/basic-1h_basic-day?lat={lat}&lon={lon}&apikey={api_key}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        agg_data = []
        for date in dates:
            heures, vent, direction_vent, precipitation, prob_precip, conv_precip = [], [], [], [], [], []
            for i, time in enumerate(data['data_1h']['time']):
                date_time = time.split(' ')[0]
                hour = int(time.split(' ')[1].split(':')[0])
                if date_time == date and start_hour <= hour <= end_hour:
                    heures.append(hour)
                    vent.append(data['data_1h']['windspeed'][i] * 3.6)
                    direction_vent.append(convert_wind_direction(data['data_1h']['winddirection'][i]))
                    precipitation.append(data['data_1h']['precipitation'][i])
                    prob_precip.append(data['data_1h']['precipitation_probability'][i])
                    conv_precip.append(data['data_1h']['convective_precipitation'][i])

            if heures:
                vent_moyen = sum(vent) / len(vent)
                precip_total = sum(precipitation)
                prob_precip_max = max(prob_precip)
                conv_precip_total = sum(conv_precip)
                direction_dominante = Counter(direction_vent).most_common(1)[0][0]

                agg_data.append({
                    'Jour': get_day_of_week(date),
                    'Date': date,
                    'Heure': '16h-19h',
                    'Vitesse du vent (km/h)': vent_moyen,
                    'Direction du vent': direction_dominante,
                    'Précipitation (mm)': precip_total,
                    'Probabilité de précipitation (%)': prob_precip_max,
                    'Précipitation convective (mm)': conv_precip_total,
                    'Lieu': location_name
                })
        return agg_data
    except requests.exceptions.HTTPError as http_err:
        st.error(f"Erreur HTTP pour {location_name} : {http_err} (Code : {response.status_code})")
        return []
    except requests.exceptions.RequestException as req_err:
        st.error(f"Erreur de requête pour {location_name} : {req_err}")
        return []

# Fonction principale
def get_weather_data_for_days(locations, api_key, dates, start_hour=16, end_hour=19):
    all_data = []
    for loc in locations:
        data = get_weather_data_for_location(loc['lat'], loc['lon'], api_key, dates, loc['name'], start_hour, end_hour)
        all_data.extend(data)
    return pd.DataFrame(all_data)

# Interface Streamlit
st.subheader("Prévisions")
# Clé API récupérée depuis la variable d'environnement
api_key = os.getenv("METEOBLUE_API_KEY")

if st.button("Afficher les prévisions"):
    with st.spinner("Chargement des prévisions..."):
        df = get_weather_data_for_days(locations, api_key, dates)
        if not df.empty:
            # Calculer les couleurs
            def couleur_vitesse(vent):
                if vent < 9:
                    return 'green'
                elif 10 <= vent <= 15:
                    return 'orange'
                else:
                    return 'red'

            def couleur_pluie(prob_precip):
                if prob_precip <= 10:
                    return 'green'
                elif 11 < prob_precip <= 18:
                    return 'orange'
                else:
                    return 'red'

            def couleur_sens_vent(row):
                direction = row['Direction du vent']
                location_name = row['Lieu']
                if location_name == 'Dent du Chat':
                    return 'green' if direction in ['N', 'O', 'N/O'] else 'red'
                elif location_name == 'Le Sapenay':
                    return 'green' if direction in ['S', 'S/O', 'O', 'N/O'] else 'red'
                else:
                    return 'green' if direction in ['S/O', 'O', 'N/O'] else 'red'

            def couleur_globale(row):
                couleurs = [row['Couleur vitesse'], row['Couleur pluie'], row['Couleur sens vent']]
                if 'red' in couleurs:
                    return 'red'
                elif 'orange' in couleurs:
                    return 'orange'
                return 'green'

            df['Couleur vitesse'] = df['Vitesse du vent (km/h)'].apply(couleur_vitesse)
            df['Couleur pluie'] = df['Probabilité de précipitation (%)'].apply(couleur_pluie)
            df['Couleur sens vent'] = df.apply(couleur_sens_vent, axis=1)
            df['Volable ?'] = df.apply(couleur_globale, axis=1)

            # Trier par date
            df = df.sort_values(by='Date')

            # Formater les colonnes numériques
            df['Vitesse du vent (km/h)'] = df['Vitesse du vent (km/h)'].round(1)
            df['Précipitation (mm)'] = df['Précipitation (mm)'].round(1)
            df['Précipitation convective (mm)'] = df['Précipitation convective (mm)'].round(1)

            # Afficher le tableau avec "Volable ?" juste après "Lieu" et sans "Jour" ni "Heure"
            st.subheader("Prévisions météo")
            styled_df = df[['Lieu', 'Volable ?', 'Vitesse du vent (km/h)', 'Direction du vent',
                            'Probabilité de précipitation (%)', 'Précipitation (mm)', 
                            'Précipitation convective (mm)']].style.apply(
                lambda x: [f"background-color: {'#f9f9f9' if i // 4 % 2 == 0 else '#ffffff'}" for i in range(len(x))], 
                axis=0
            ).set_properties(**{
                'border': '1px solid #dddddd',
                'text-align': 'center',
                'vertical-align': 'middle',
                'padding': '12px',
                'font-size': '1em'
            }).applymap(lambda x: f'background-color: {x}' if x in ['red', 'green', 'orange'] else '', subset=['Volable ?'])

            st.dataframe(styled_df, use_container_width=True, height=500)

            # Bouton pour télécharger en CSV
            csv = df.to_csv(index=False)
            st.download_button(
                label="Télécharger CSV",
                data=csv,
                file_name="previsions_meteo.csv",
                mime="text/csv",
                key="download-csv"
            )
        else:
            st.warning("Aucune donnée disponible. Vérifiez votre clé API ou contactez Meteoblue.")
