import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import time

st.set_page_config(page_title="MAS Santé Dashboard Avancé", layout="wide")

st.title("Dashboard Santé - MAS Avancé")

df = pd.read_csv("diet_recommendations_dataset.csv")
st.dataframe(df)

st.sidebar.header("Filtres patients")
disease_filter = st.sidebar.multiselect("Maladie", df['Disease_Type'].unique(), default=df['Disease_Type'].unique())
gender_filter = st.sidebar.multiselect("Sexe", df['Gender'].unique(), default=df['Gender'].unique())
activity_filter = st.sidebar.multiselect("Niveau d'activité", df['Physical_Activity_Level'].unique(), default=df['Physical_Activity_Level'].unique())
diet_filter = st.sidebar.multiselect("Recommandation diététique", df['Diet_Recommendation'].unique(), default=df['Diet_Recommendation'].unique())

filtered_df = df[(df['Disease_Type'].isin(disease_filter)) &
                 (df['Gender'].isin(gender_filter)) &
                 (df['Physical_Activity_Level'].isin(activity_filter)) &
                 (df['Diet_Recommendation'].isin(diet_filter))]

st.sidebar.header("Nombre de patients")
max_patients = filtered_df.shape[0]
num_patients = st.sidebar.slider("Choisir le nombre de patients", 1, max_patients, min(5, max_patients))

filtered_df = filtered_df.sample(n=num_patients, random_state=42)

st.subheader("Patients utilisés")
st.dataframe(filtered_df)

days = st.slider("Nombre de jours", 1, 60, 30)
play = st.button("▶️ Play simulation")

activity_factor = {"Sedentary":0.9,"Moderate":1.0,"Active":1.1}

weights_dict = {pid: [] for pid in filtered_df['Patient_ID']}
bmi_dict = {pid: [] for pid in filtered_df['Patient_ID']}
glucose_dict = {pid: [] for pid in filtered_df['Patient_ID']}
chol_dict = {pid: [] for pid in filtered_df['Patient_ID']}

current_weight = {}
for _, row in filtered_df.iterrows():
    current_weight[row['Patient_ID']] = row['Weight_kg']

chart = st.empty()

for day in range(days if play else 1):
    fig, ax = plt.subplots()

    avg_bmi = sum(current_weight.values()) / len(current_weight)

    for _, row in filtered_df.iterrows():
        pid = row['Patient_ID']
        height = row['Height_cm']
        adherence = row['Adherence_to_Diet_Plan']
        activity = activity_factor.get(row['Physical_Activity_Level'],1.0)

        social_influence = 1 + (avg_bmi - 25)/100
        calories = 2000 * (adherence/100) * activity * social_influence

        current_weight[pid] += (calories - 2500)/7700
        bmi = current_weight[pid]/(height/100)**2

        if bmi > 30:
            glucose = row['Glucose_mg/dL'] * 1.05
            chol = row['Cholesterol_mg/dL'] * 1.03
        else:
            glucose = row['Glucose_mg/dL']
            chol = row['Cholesterol_mg/dL']

        weights_dict[pid].append(current_weight[pid])
        bmi_dict[pid].append(bmi)
        glucose_dict[pid].append(glucose)
        chol_dict[pid].append(chol)

        ax.plot(weights_dict[pid], label=pid)

    ax.set_title(f"Jour {day+1}")
    ax.legend()
    chart.pyplot(fig)

    if play:
        time.sleep(0.2)

final_data = []
for pid in filtered_df['Patient_ID']:
    final_data.append({
        "Patient_ID": pid,
        "Poids_final": weights_dict[pid][-1],
        "BMI_final": bmi_dict[pid][-1],
        "Glucose_final": glucose_dict[pid][-1],
        "Cholesterol_final": chol_dict[pid][-1]
    })

final_df = pd.DataFrame(final_data)

reco = []
for _, row in final_df.iterrows():
    msgs = []
    if row['BMI_final'] > 30:
        msgs.append("Obésité")
    if row['Glucose_final'] > 125:
        msgs.append("Hyperglycémie")
    if row['Cholesterol_final'] > 200:
        msgs.append("Hypercholestérolémie")
    reco.append(", ".join(msgs))
final_df['Recommandation'] = reco

st.subheader("Résultats finaux")
st.dataframe(final_df)

risk_score = ((final_df['BMI_final']>30).sum() +
              (final_df['Glucose_final']>125).sum() +
              (final_df['Cholesterol_final']>200).sum())

st.subheader("Score global de santé")
st.metric("Score de risque global", risk_score)

fig, ax = plt.subplots()
sns.heatmap(final_df.set_index("Patient_ID")[["BMI_final","Glucose_final","Cholesterol_final"]], annot=True, cmap="YlOrRd", ax=ax)
st.pyplot(fig)