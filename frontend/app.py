import io
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from auth_cookies import (
    bootstrap_cookies,
    clear_auth_token,
    restore_session_from_cookie,
    save_auth_token,
)
from ui import SECTIONS, inject_premium_css, page_header, plotly_theme, sidebar_branding

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
PUBLIC_API_URL = os.getenv("PUBLIC_API_URL", API_URL).rstrip("/")
API_DOCS = f"{PUBLIC_API_URL}/docs"
PROPERTY_COLUMNS = [
    "id",
    "title",
    "location",
    "neighborhood",
    "price",
    "bedrooms",
    "bathrooms",
    "area_sqm",
    "price_per_sqm",
    "property_type",
    "created_at",
    "created_by_id",
]

st.set_page_config(
    page_title="Real Estate Data Engine",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_premium_css()


def format_error(response: requests.Response) -> str:
    try:
        payload = response.json()
    except Exception:
        return response.text or f"Gabim HTTP {response.status_code}"
    detail = payload.get("detail", payload)
    if isinstance(detail, list):
        parts = []
        for item in detail:
            if isinstance(item, dict):
                loc = ".".join(str(piece) for piece in item.get("loc", []))
                parts.append(f"{loc}: {item.get('msg', item)}")
            else:
                parts.append(str(item))
        return "; ".join(parts)
    return str(detail)


def api_request(method: str, path: str, payload=None, params=None, token=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.request(
        method,
        f"{API_URL}{path}",
        json=payload,
        params=params,
        headers=headers,
        timeout=30,
    )
    if response.status_code >= 400:
        raise RuntimeError(format_error(response))
    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def fetch_cities() -> list[str]:
    try:
        return api_request("GET", "/api/locations/cities")["cities"]
    except Exception:
        return ["Prishtinë", "Prizren", "Pejë", "Ferizaj", "Gjakovë", "Gjilan"]


def fetch_neighborhoods(city: str) -> list[str]:
    try:
        return api_request(
            "GET",
            "/api/locations/neighborhoods",
            params={"location": city},
        )["neighborhoods"]
    except Exception:
        return []


def pick_neighborhood(city: str, current: str | None = None) -> str | None:
    if city.strip() != "Prishtinë":
        return None
    options = fetch_neighborhoods(city)
    if not options:
        return None
    choices = ["— Pa specifikuar —"] + options + ["Tjetër"]
    if current and current in options:
        default = current
    elif current:
        default = "Tjetër"
    else:
        default = "— Pa specifikuar —"
    choice = st.selectbox("Lagjeta / rruga", choices, index=choices.index(default))
    if choice == "— Pa specifikuar —":
        return None
    if choice == "Tjetër":
        custom = st.text_input(
            "Shkruaj lagjen / rrugën",
            value=current if current not in options else "",
        )
        return custom.strip() or None
    return choice


def fetch_properties(page: int, page_size: int, location: str, neighborhood: str, min_price, max_price):
    params: dict = {"page": page, "page_size": page_size}
    if location:
        params["location"] = location
    if neighborhood:
        params["neighborhood"] = neighborhood
    if min_price is not None:
        params["min_price"] = min_price
    if max_price is not None:
        params["max_price"] = max_price
    return api_request("GET", "/api/properties", params=params)


def fetch_all_properties() -> pd.DataFrame:
    page = 1
    rows: list = []
    total = 0
    while True:
        data = fetch_properties(page, 200, "", "", None, None)
        total = int(data["total"])
        batch = data["items"]
        rows.extend(batch)
        if not batch or len(rows) >= total:
            break
        page += 1
    if not rows:
        return pd.DataFrame(columns=PROPERTY_COLUMNS)
    return pd.DataFrame(rows)


def rename_properties(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.rename(
        columns={
            "id": "ID",
            "title": "Titulli",
            "location": "Qyteti",
            "neighborhood": "Lagjeta / rruga",
            "price": "Çmimi (EUR)",
            "bedrooms": "Dhoma gjumi",
            "bathrooms": "Banjo",
            "area_sqm": "Sipërfaqja (m²)",
            "price_per_sqm": "Çmimi / m²",
            "property_type": "Lloji",
            "created_at": "Krijuar më",
        }
    )


def prepare_chart_data(frame: pd.DataFrame) -> pd.DataFrame:
    chart_data = frame.copy()
    for column in ["price", "area_sqm", "price_per_sqm"]:
        if column in chart_data.columns:
            chart_data[column] = pd.to_numeric(chart_data[column], errors="coerce")
    return chart_data


def property_label(row: pd.Series) -> str:
    nb = row.get("neighborhood") or ""
    suffix = f" — {nb}" if nb and str(nb) != "nan" else ""
    return f"ID {row['id']}: {row['title']} ({row['location']}{suffix})"


def find_similar_properties(
    frame: pd.DataFrame,
    city: str,
    property_type: str,
    area_sqm: float,
    tolerance: float = 0.25,
) -> pd.DataFrame:
    if frame.empty:
        return frame
    data = prepare_chart_data(frame)
    mask = (data["location"] == city) & (data["property_type"] == property_type)
    subset = data[mask].copy()
    if subset.empty:
        return subset
    low = area_sqm * (1 - tolerance)
    high = area_sqm * (1 + tolerance)
    return subset[(subset["area_sqm"] >= low) & (subset["area_sqm"] <= high)]


for key, default in [
    ("token", None),
    ("email", None),
    ("role", None),
    ("user_id", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

bootstrap_cookies()


def _validate_token(token: str) -> dict:
    return api_request("GET", "/api/auth/me", token=token)


restore_session_from_cookie(_validate_token)

with st.sidebar:
    sidebar_branding()
    st.divider()
    st.header("Llogaria")
    st.caption("Shtimi / ndryshimi i pronave kërkon hyrje (JWT).")
    if st.session_state.token:
        st.success(f"I kyçur: {st.session_state.email}")
        if st.session_state.role:
            st.caption(f"Roli: **{st.session_state.role}**")
        if st.button("Dil", use_container_width=True):
            clear_auth_token()
            st.session_state.token = None
            st.session_state.email = None
            st.session_state.role = None
            st.session_state.user_id = None
            st.session_state.pop("_re_auth_restore_attempted", None)
            st.rerun()
    else:
        auth_mode = st.radio("Veprimi", ["Hyrje", "Regjistrim"], horizontal=True)
        email = st.text_input("Email")
        password = st.text_input("Fjalëkalimi", type="password")
        if auth_mode == "Regjistrim":
            if st.button("Krijo llogarinë", use_container_width=True):
                try:
                    api_request(
                        "POST",
                        "/api/auth/register",
                        payload={"email": email, "password": password, "role": "user"},
                    )
                    token_data = api_request(
                        "POST",
                        "/api/auth/login",
                        payload={"email": email, "password": password},
                    )
                    st.session_state.token = token_data["access_token"]
                    st.session_state.email = email
                    profile = api_request("GET", "/api/auth/me", token=st.session_state.token)
                    st.session_state.role = profile.get("role")
                    st.session_state.user_id = profile.get("id")
                    save_auth_token(st.session_state.token)
                    st.session_state.pop("_re_auth_restore_attempted", None)
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        elif st.button("Hyr", use_container_width=True):
            try:
                token_data = api_request(
                    "POST",
                    "/api/auth/login",
                    payload={"email": email, "password": password},
                )
                st.session_state.token = token_data["access_token"]
                st.session_state.email = email
                profile = api_request("GET", "/api/auth/me", token=st.session_state.token)
                st.session_state.role = profile.get("role")
                st.session_state.user_id = profile.get("id")
                save_auth_token(st.session_state.token)
                st.session_state.pop("_re_auth_restore_attempted", None)
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.divider()
    section = st.radio("Navigimi", SECTIONS, label_visibility="collapsed")
    st.caption(f"Seksioni: **{section}**")
    st.divider()
    if st.session_state.role == "admin":
        st.link_button("Hap API (Swagger)", API_DOCS, use_container_width=True)

try:
    with st.spinner("Duke sinkronizuar të dhënat..."):
        all_properties = fetch_all_properties()
except Exception as exc:
    st.error(
        f"Nuk u lidha me API-n te {API_URL}. "
        f"Nisni `docker compose up` dhe prisni backend-in. Detaje: {exc}"
    )
    st.stop()

# ——— Dashboard ———
if section == "Dashboard analitik":
    page_header(
        "Dashboard analitik",
        "Statistika dhe vizualizime mbi pronat në databazë (PostgreSQL).",
    )
    if all_properties.empty:
        st.info("Nuk ka prona. Kontrolloni ETL ose shtoni prona te seksioni Pronat.")
    else:
        chart_data = prepare_chart_data(all_properties)
        f1, f2 = st.columns(2)
        with f1:
            cities = ["Të gjitha"] + sorted(chart_data["location"].dropna().unique().tolist())
            dash_city = st.selectbox("Filtro qytetin (dashboard)", cities, key="dash_city")
        with f2:
            types = ["Të gjitha"] + sorted(chart_data["property_type"].dropna().unique().tolist())
            dash_type = st.selectbox("Filtro llojin", types, key="dash_type")

        filtered = chart_data.copy()
        if dash_city != "Të gjitha":
            filtered = filtered[filtered["location"] == dash_city]
        if dash_type != "Të gjitha":
            filtered = filtered[filtered["property_type"] == dash_type]

        if filtered.empty:
            st.warning("Nuk ka të dhëna për këta filtra.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Prona", len(filtered))
            c2.metric("Çmimi mesatar", f"{filtered['price'].mean():,.0f} EUR")
            c3.metric("€ / m² mesatar", f"{filtered['price_per_sqm'].mean():,.0f}")
            c4.metric("Sipërfaqja mes.", f"{filtered['area_sqm'].mean():,.0f} m²")

            g1, g2 = st.columns(2)
            with g1:
                by_city = (
                    filtered.groupby("location", as_index=False)["price"]
                    .mean()
                    .sort_values("price", ascending=False)
                )
                fig = px.bar(
                    by_city,
                    x="location",
                    y="price",
                    title="Çmimi mesatar sipas qytetit",
                    labels={"location": "Qyteti", "price": "EUR"},
                    color="location",
                )
                st.plotly_chart(plotly_theme(fig), use_container_width=True)

            with g2:
                by_sqm = (
                    filtered.groupby("location", as_index=False)["price_per_sqm"]
                    .mean()
                    .sort_values("price_per_sqm", ascending=False)
                )
                fig = px.bar(
                    by_sqm,
                    x="location",
                    y="price_per_sqm",
                    title="Çmimi për m² sipas qytetit",
                    labels={"location": "Qyteti", "price_per_sqm": "EUR/m²"},
                    color="location",
                )
                st.plotly_chart(plotly_theme(fig), use_container_width=True)

            prishtina = filtered[
                (filtered["location"] == "Prishtinë")
                & filtered["neighborhood"].notna()
                & (filtered["neighborhood"].astype(str).str.strip() != "")
            ]
            if not prishtina.empty:
                by_nb = (
                    prishtina.groupby("neighborhood", as_index=False)["price"]
                    .mean()
                    .sort_values("price", ascending=False)
                )
                fig = px.bar(
                    by_nb,
                    x="neighborhood",
                    y="price",
                    title="Prishtinë — çmimi mesatar sipas lagjes",
                    labels={"neighborhood": "Lagjeta", "price": "EUR"},
                )
                st.plotly_chart(plotly_theme(fig), use_container_width=True)

            fig = px.scatter(
                filtered,
                x="area_sqm",
                y="price",
                color="property_type",
                hover_data=["title", "location", "neighborhood", "price_per_sqm"],
                title="Sipërfaqja kundrejt çmimit",
                labels={"area_sqm": "m²", "price": "EUR", "property_type": "Lloji"},
            )
            st.plotly_chart(plotly_theme(fig), use_container_width=True)

# ——— Predict ———
elif section == "Parashikimi i çmimit":
    page_header(
        "Parashikimi i çmimit",
        "Random Forest mbi të dhënat e ruajtura — `POST /api/predict`.",
    )
    if all_properties.empty:
        location_options = fetch_cities()
        type_options = ["Apartment", "House"]
    else:
        location_options = sorted(all_properties["location"].dropna().unique().tolist())
        type_options = sorted(all_properties["property_type"].dropna().unique().tolist())

    col_a, col_b = st.columns(2)
    with col_a:
        city_options = fetch_cities() or location_options
        location_choice = st.selectbox("Qyteti", city_options + ["Tjetër"])
        custom_location = ""
        if location_choice == "Tjetër":
            custom_location = st.text_input("Qytet i ri")
        city_for_predict = custom_location.strip() if location_choice == "Tjetër" else location_choice
        neighborhood_predict = None
        if city_for_predict == "Prishtinë":
            st.caption("Lagjet vlejnë vetëm për Prishtinë.")
            neighborhood_predict = pick_neighborhood(city_for_predict)
    with col_b:
        type_choice = st.selectbox("Lloji i pronës", type_options + ["Tjetër"])
        custom_type = ""
        if type_choice == "Tjetër":
            custom_type = st.text_input("Lloj i ri")
        bedrooms = st.number_input("Dhoma gjumi", 0, 20, 2)
        bathrooms = st.number_input("Banjo", 0, 20, 1)
        area_sqm = st.number_input("Sipërfaqja (m²)", 1.0, 2000.0, 70.0)

    if st.button("Parashiko çmimin", type="primary", use_container_width=True):
        location = custom_location.strip() if location_choice == "Tjetër" else location_choice
        property_type = custom_type.strip() if type_choice == "Tjetër" else type_choice
        if not location or not property_type:
            st.warning("Plotësoni qytetin dhe llojin.")
        else:
            try:
                with st.spinner("Duke parashikuar..."):
                    result = api_request(
                        "POST",
                        "/api/predict",
                        payload={
                            "location": location,
                            "neighborhood": neighborhood_predict,
                            "bedrooms": int(bedrooms),
                            "bathrooms": int(bathrooms),
                            "area_sqm": float(area_sqm),
                            "property_type": property_type,
                        },
                    )
                predicted = float(result["predicted_price"])
                m1, m2, m3 = st.columns(3)
                m1.metric("Çmimi i parashikuar", f"{predicted:,.0f} EUR")
                m2.metric("EUR / m²", f"{predicted / float(area_sqm):,.0f}")
                similar = find_similar_properties(
                    all_properties, location, property_type, float(area_sqm)
                )
                if not similar.empty:
                    ref = float(similar["price"].mean())
                    m3.metric("Mesatarja e ngjashme (DB)", f"{ref:,.0f} EUR")
                    st.caption(
                        f"Bazuar në {len(similar)} prona të ngjashme "
                        f"(±25% sipërfaqe, i njëjti qytet dhe lloj)."
                    )
                else:
                    m3.metric("Mesatarja e ngjashme (DB)", "—")
                    st.caption("Nuk u gjetën prona të ngjashme në databazë për krahasim.")
            except Exception as exc:
                st.error(str(exc))

# ——— Properties ———
elif section == "Pronat":
    page_header("Menaxhimi i pronave", "Lexim publik, shtim/ndryshim me JWT, fshirje për admin.")
    filter_location, filter_neighborhood, filter_min, filter_max = st.columns(4)
    with filter_location:
        location_filter = st.text_input("Qyteti", value="")
    with filter_neighborhood:
        neighborhood_filter = st.text_input("Lagjeta (Prishtinë)", placeholder="Lakrishtë")
    with filter_min:
        min_price = st.number_input("Çmimi min", min_value=0.0, value=0.0, step=1000.0)
    with filter_max:
        max_price = st.number_input("Çmimi max", min_value=0.0, value=0.0, step=1000.0)

    page = st.number_input("Faqja", min_value=1, value=1, step=1)
    page_size = st.selectbox("Rreshta për faqe", [5, 10, 20, 50], index=1)
    min_arg = float(min_price) if min_price > 0 else None
    max_arg = float(max_price) if max_price > 0 else None

    try:
        listing = fetch_properties(
            int(page),
            int(page_size),
            location_filter.strip(),
            neighborhood_filter.strip(),
            min_arg,
            max_arg,
        )
    except Exception as exc:
        st.error(str(exc))
        listing = {"total": 0, "items": []}

    st.markdown(f"**Gjithsej:** {listing['total']} prona")
    table = pd.DataFrame(listing["items"])
    if table.empty:
        st.info("Nuk u gjet asnjë pronë.")
    else:
        st.dataframe(rename_properties(table), use_container_width=True, hide_index=True)

    st.subheader("Shto pronë të re")
    if not st.session_state.token:
        st.info("Hyni nga sidebar për të shtuar prona.")
    else:
        with st.form("create_property"):
            title = st.text_input("Titulli")
            cities = fetch_cities()
            city = st.selectbox("Qyteti", cities)
            neighborhood = None
            if city == "Prishtinë":
                neighborhood = pick_neighborhood(city)
            property_type = st.selectbox("Lloji", ["Apartment", "House", "Villa", "Studio"])
            price = st.number_input("Çmimi (EUR)", min_value=1.0, value=80000.0, step=500.0)
            new_bedrooms = st.number_input("Dhoma gjumi", min_value=0, value=2, step=1)
            new_bathrooms = st.number_input("Banjo", min_value=0, value=1, step=1)
            new_area = st.number_input("Sipërfaqja (m²)", min_value=1.0, value=75.0, step=1.0)
            if st.form_submit_button("Ruaj pronën", use_container_width=True):
                if not title.strip():
                    st.warning("Titulli është i detyrueshëm.")
                else:
                    try:
                        created = api_request(
                            "POST",
                            "/api/properties",
                            token=st.session_state.token,
                            payload={
                                "title": title.strip(),
                                "location": city.strip(),
                                "neighborhood": neighborhood,
                                "price": float(price),
                                "bedrooms": int(new_bedrooms),
                                "bathrooms": int(new_bathrooms),
                                "area_sqm": float(new_area),
                                "property_type": property_type,
                            },
                        )
                        st.success(
                            f"U ruajt. Çmimi / m²: {float(created['price_per_sqm']):,.2f} EUR."
                        )
                    except Exception as exc:
                        st.error(str(exc))

    edit_id = None
    if not table.empty and st.session_state.token:
        if st.session_state.role == "admin":
            editable_table = table
        elif st.session_state.user_id is not None and "created_by_id" in table.columns:
            editable_table = table[table["created_by_id"] == st.session_state.user_id]
        else:
            editable_table = table.iloc[0:0]

        if editable_table.empty and st.session_state.role != "admin":
            st.info("Ndryshoni vetëm pronat që keni shtuar ju. CSV/ETL → admin.")
        elif not editable_table.empty:
            st.subheader("Ndrysho pronë")
            edit_id = st.selectbox(
                "Zgjidh pronën",
                editable_table["id"].tolist(),
                format_func=lambda pid: property_label(
                    editable_table.loc[editable_table["id"] == pid].iloc[0]
                ),
            )

        if edit_id is not None:
            try:
                current = api_request("GET", f"/api/properties/{edit_id}")
            except Exception as exc:
                st.error(str(exc))
                current = None
        if edit_id is not None and current:
            type_options = ["Apartment", "House", "Villa", "Studio"]
            type_index = (
                type_options.index(current["property_type"])
                if current["property_type"] in type_options
                else 0
            )
            with st.form("update_property"):
                u_title = st.text_input("Titulli", value=current["title"])
                u_cities = fetch_cities()
                u_city_index = (
                    u_cities.index(current["location"])
                    if current["location"] in u_cities
                    else 0
                )
                u_city = st.selectbox("Qyteti", u_cities, index=u_city_index)
                u_neighborhood = (
                    pick_neighborhood(u_city, current.get("neighborhood"))
                    if u_city == "Prishtinë"
                    else None
                )
                u_type = st.selectbox("Lloji", type_options, index=type_index)
                u_price = st.number_input("Çmimi (EUR)", value=float(current["price"]), step=500.0)
                u_bedrooms = st.number_input("Dhoma", value=int(current["bedrooms"]))
                u_bathrooms = st.number_input("Banjo", value=int(current["bathrooms"]))
                u_area = st.number_input("m²", value=float(current["area_sqm"]))
                if st.form_submit_button("Përditëso", use_container_width=True):
                    try:
                        updated = api_request(
                            "PUT",
                            f"/api/properties/{edit_id}",
                            token=st.session_state.token,
                            payload={
                                "title": u_title.strip(),
                                "location": u_city.strip(),
                                "neighborhood": u_neighborhood,
                                "price": float(u_price),
                                "bedrooms": int(u_bedrooms),
                                "bathrooms": int(u_bathrooms),
                                "area_sqm": float(u_area),
                                "property_type": u_type,
                            },
                        )
                        st.success(f"Përditësuar. €/m²: {float(updated['price_per_sqm']):,.2f}")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

        if st.session_state.role == "admin":
            st.subheader("Fshi pronë (admin)")
            del_id = st.selectbox("ID", table["id"].tolist(), key="del_id")
            if st.button("Fshi", type="primary"):
                try:
                    api_request(
                        "DELETE",
                        f"/api/properties/{del_id}",
                        token=st.session_state.token,
                    )
                    st.success("U fshi.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

# ——— Report ———
elif section == "Raport & eksport":
    page_header(
        "Raport & eksport",
        "Tregues kryesorë dhe shkarkim CSV për analizë të mëtejshme.",
    )
    if all_properties.empty:
        st.info("Nuk ka të dhëna për raport.")
    else:
        data = prepare_chart_data(all_properties)
        by_city = data.groupby("location")["price"].agg(["mean", "count"]).reset_index()
        by_city.columns = ["Qyteti", "Çmimi mesatar", "Numri i pronave"]
        top_city = by_city.sort_values("Çmimi mesatar", ascending=False).iloc[0]

        apt_count = int((data["property_type"] == "Apartment").sum())
        house_count = int((data["property_type"] == "House").sum())

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Total prona", len(data))
        k2.metric("Banesa (Apartment)", apt_count)
        k3.metric("Shtëpi (House)", house_count)
        k4.metric("Çmimi mesatar global", f"{data['price'].mean():,.0f} EUR")
        k5.metric("€/m² mesatar", f"{data['price_per_sqm'].mean():,.0f}")
        st.caption(f"Qyteti më i shtrenjtë (mesatar): **{top_city['Qyteti']}**")

        st.subheader("Përmbledhje sipas qytetit")
        st.dataframe(
            by_city.assign(**{"Çmimi mesatar": by_city["Çmimi mesatar"].round(2)}),
            use_container_width=True,
            hide_index=True,
        )

        type_summary = (
            data.groupby("property_type")
            .size()
            .reset_index(name="Numri")
            .rename(columns={"property_type": "Lloji"})
        )
        fig = px.pie(
            type_summary,
            names="Lloji",
            values="Numri",
            title="Shpërndarja sipas llojit (numri i pronave)",
        )
        st.plotly_chart(plotly_theme(fig), use_container_width=True)

        export_df = rename_properties(data)
        buffer = io.StringIO()
        export_df.to_csv(buffer, index=False, encoding="utf-8-sig")
        st.download_button(
            "Shkarko raportin (CSV)",
            data=buffer.getvalue(),
            file_name="realestate_raport.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ——— Compare ———
elif section == "Krahaso prona":
    page_header(
        "Krahaso prona",
        "Krahasim dy-prona ose referencë me mesataren e tregut në databazë.",
    )
    if all_properties.empty:
        st.info("Shtoni prona për të krahasuar.")
    else:
        data = prepare_chart_data(all_properties)
        labels = {int(row["id"]): property_label(row) for _, row in data.iterrows()}
        ids = list(labels.keys())

        mode = st.radio("Mënyra", ["Krahaso 2 prona", "Referencë vs mesatarja e ngjashme"], horizontal=True)

        if mode == "Krahaso 2 prona":
            c1, c2 = st.columns(2)
            with c1:
                id_a = st.selectbox("Prona A", ids, format_func=lambda i: labels[i])
            with c2:
                id_b = st.selectbox("Prona B", ids, index=min(1, len(ids) - 1), format_func=lambda i: labels[i])
            row_a = data[data["id"] == id_a].iloc[0]
            row_b = data[data["id"] == id_b].iloc[0]
            compare = pd.DataFrame(
                {
                    "Treguesi": ["Çmimi", "€/m²", "m²", "Dhoma", "Banjo", "Qyteti", "Lagjeta"],
                    labels[id_a]: [
                        f"{row_a['price']:,.0f} EUR",
                        f"{row_a['price_per_sqm']:,.0f}",
                        f"{row_a['area_sqm']:,.0f}",
                        int(row_a["bedrooms"]),
                        int(row_a["bathrooms"]),
                        row_a["location"],
                        row_a.get("neighborhood") or "—",
                    ],
                    labels[id_b]: [
                        f"{row_b['price']:,.0f} EUR",
                        f"{row_b['price_per_sqm']:,.0f}",
                        f"{row_b['area_sqm']:,.0f}",
                        int(row_b["bedrooms"]),
                        int(row_b["bathrooms"]),
                        row_b["location"],
                        row_b.get("neighborhood") or "—",
                    ],
                }
            )
            st.dataframe(compare, use_container_width=True, hide_index=True)
        else:
            ref_id = st.selectbox("Prona referencë", ids, format_func=lambda i: labels[i])
            row = data[data["id"] == ref_id].iloc[0]
            similar = find_similar_properties(
                data,
                str(row["location"]),
                str(row["property_type"]),
                float(row["area_sqm"]),
            )
            st.markdown(
                f"**{labels[ref_id]}** — çmimi: **{row['price']:,.0f} EUR**"
            )
            if similar.empty:
                st.warning("Nuk ka prona të ngjashme (±25% m², i njëjti qytet/lloj).")
            else:
                avg = similar["price"].mean()
                diff = float(row["price"]) - avg
                st.metric("Mesatarja e ngjashme", f"{avg:,.0f} EUR", delta=f"{diff:+,.0f} EUR vs referenca")
                st.dataframe(rename_properties(similar), use_container_width=True, hide_index=True)

# ——— About ———
else:
    page_header(
        "Rreth platformës",
        "Real Estate Data Engine — projekt për procesimin dizajnues të të dhënave.",
    )
    st.markdown(
        """
        ### Rrjedha e të dhënave
        1. **CSV** (`backend/data.csv`) → **ETL** (Pandas: pastrim, `price_per_sqm`)
        2. **PostgreSQL** — ruajtje me constraint-e dhe indekse
        3. **FastAPI** — REST + JWT + CRUD + parashikim ML
        4. **Streamlit** — dashboard, raporte, menaxhim pronash
        """
    )
    st.markdown(
        """
        ```mermaid
        flowchart LR
          CSV --> ETL
          ETL --> DB[(PostgreSQL)]
          DB --> API[FastAPI]
          API --> UI[Streamlit]
          API --> ML[Random Forest]
        ```
        """
    )
    st.subheader("Rolet")
    st.markdown(
        """
        | Roli | Qasja |
        |------|--------|
        | **Vizitor** | Dashboard, parashikim, lista e pronave |
        | **User** | + shton / ndryshon **pronat e veta** |
        | **Admin** | + ndryshon/fshin **çdo** pronë (edhe ETL) |
        """
    )
    st.subheader("Stack teknologjik")
    st.markdown(
        """
        - **Frontend:** Streamlit, Plotly, Pandas  
        - **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic  
        - **DB:** PostgreSQL 16  
        - **ML:** Scikit-Learn (RandomForestRegressor)  
        - **Deploy:** Docker Compose  
        """
    )
    st.subheader("Dokumentacion")
    docs_md = ""
    if st.session_state.role == "admin":
        docs_md += f"- API interaktive (admin): [{API_DOCS}]({API_DOCS})\n"
    docs_md += (
        "- Specifikimi: `docs/SPECIFICATION.md`\n"
        "- Arkitektura: `docs/ARCHITECTURE.md`"
    )
    st.markdown(docs_md)
    st.info(
        "Kufizim: dataset i vogël — modeli ML është demonstrues. "
        "Pas shtimit të shumë pronave, rinisni backend-in që modeli të ritrajnohet."
    )
