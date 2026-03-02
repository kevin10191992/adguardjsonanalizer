import streamlit as st
import pandas as pd
import json

st.set_page_config(page_title="DNS SOC Dashboard", layout="wide")
st.title("🛡️ DNS Security Dashboard")

uploaded_file = st.file_uploader("Sube tu querylog.json", type=["json"])

# 🧠 Clasificación simple por empresa
def classify_company(domain):
    domain = domain.lower()

    if "google" in domain or "gstatic" in domain:
        return "Google"
    if "facebook" in domain or "fbcdn" in domain:
        return "Meta"
    if "microsoft" in domain or "msn" in domain:
        return "Microsoft"
    if "tiktok" in domain:
        return "TikTok"
    if "amazon" in domain or "aws" in domain:
        return "Amazon"
    return "Otros"

if uploaded_file:
    data = json.load(uploaded_file)
    records = data.get("data", [])

    rows = []

    for r in records:
        question = r.get("question", {})
        name = question.get("name")
        time = r.get("time")
        status = r.get("status")
        answer = r.get("answer", "")

        if name and time:
            parts = name.split(".")
            base_domain = ".".join(parts[-2:]) if len(parts) >= 2 else name
            tld = parts[-1] if len(parts) >= 1 else ""

            blocked = False

            # Normalizar claves
            status = str(r.get("status") or r.get("Status") or "").lower()
            response = str(r.get("response") or r.get("Response") or "")
            rules = r.get("rules") or r.get("Rule(s)")

            if "blocked" in status:
                blocked = True
            elif "0.0.0.0" in response:
                blocked = True
            elif rules:
                blocked = True

            rows.append({
                "domain": name,
                "base_domain": base_domain,
                "tld": tld,
                "time": pd.to_datetime(time, errors="coerce"),
                "blocked": blocked,
                "company": classify_company(name)
            })

    df = pd.DataFrame(rows)

    if not df.empty:
        df = df.dropna(subset=["time"])
        df = df.sort_values("time")

        # 📅 Filtro fecha
        min_date = df["time"].min().date()
        max_date = df["time"].max().date()

        st.sidebar.header("📅 Filtro de fechas")
        start_date, end_date = st.sidebar.date_input(
            "Selecciona el rango:",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

        show_only_blocked = st.sidebar.checkbox("Mostrar solo bloqueados")

        mask = (df["time"].dt.date >= start_date) & (df["time"].dt.date <= end_date)
        filtered_df = df.loc[mask]

        if show_only_blocked:
            filtered_df = filtered_df[filtered_df["blocked"] == True]

        blocked_df = filtered_df[filtered_df["blocked"] == True]

        # 🔢 KPIs
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Consultas", len(filtered_df))
        col2.metric("Bloqueadas", len(blocked_df))
        col3.metric(
            "% Bloqueo",
            f"{(len(blocked_df)/len(filtered_df)*100):.2f}%" if len(filtered_df) > 0 else "0%"
        )
        col4.metric("Dominios Únicos", filtered_df["domain"].nunique())

        st.divider()

        # 📊 Comparativa Permitidos vs Bloqueados
        st.subheader("📊 Permitidos vs Bloqueados")
        st.bar_chart(filtered_df["blocked"].value_counts())

        # 🚫 Top dominios bloqueados
        st.subheader("🚫 Top 20 Dominios Más Bloqueados")
        st.bar_chart(blocked_df["domain"].value_counts().head(20))

        # ⏰ Bloqueos por hora
        st.subheader("⏰ Bloqueos por Hora del Día")
        if not blocked_df.empty:
            hourly = blocked_df.groupby(blocked_df["time"].dt.hour).size()
            st.line_chart(hourly)

        # 🌎 Bloqueos por TLD
        st.subheader("🌎 Bloqueos por TLD")
        st.bar_chart(blocked_df["tld"].value_counts().head(10))

        # 🏢 Clasificación por empresa
        st.subheader("🏢 Clasificación por Empresa")
        st.bar_chart(filtered_df["company"].value_counts())

        # 📥 Exportar CSV
        st.subheader("📥 Exportar Datos Filtrados")
        csv = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Descargar CSV",
            csv,
            "dns_analysis.csv",
            "text/csv"
        )

        st.subheader("📋 Datos Detallados")
        st.dataframe(filtered_df)