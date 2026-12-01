"""
Dashboard de filmes (Netflix) — Streamlit + Firestore + PostgreSQL
Autora: Cinthya Caroni Flores Gallegos

Funciones:
  * Lee la colección `movies` de Firestore en un DataFrame base (al arrancar la app).
  * Sidebar: mostrar todos los filmes, buscar por título, filtrar por director
    y formulario para agregar un filme nuevo a Firestore.
  * Libro de visitas en PostgreSQL (Aiven): registrar y consultar comentarios.

Credenciales: se leen de st.secrets (archivo .streamlit/secrets.toml en local
o "Secrets" en Streamlit Community Cloud). Nunca se suben al repositorio.
"""

import json

import pandas as pd
import psycopg2
import streamlit as st
from google.cloud import firestore
from google.oauth2 import service_account

st.set_page_config(page_title="Netflix app", page_icon="🎬", layout="wide")

COLECCION_FILMES = "movies"

# Datos iniciales: se insertan solo si la colección `movies` está vacía
FILMES_INICIALES = [
    {"name": "The Irishman", "genre": "Crime", "director": "Martin Scorsese", "company": "Netflix"},
    {"name": "Roma", "genre": "Drama", "director": "Alfonso Cuarón", "company": "Netflix"},
    {"name": "Marriage Story", "genre": "Drama", "director": "Noah Baumbach", "company": "Netflix"},
    {"name": "The Two Popes", "genre": "Biography", "director": "Fernando Meirelles", "company": "Netflix"},
    {"name": "Glass Onion", "genre": "Mystery", "director": "Rian Johnson", "company": "Netflix"},
    {"name": "The Power of the Dog", "genre": "Drama", "director": "Jane Campion", "company": "Netflix"},
    {"name": "Don't Look Up", "genre": "Comedy", "director": "Adam McKay", "company": "Netflix"},
    {"name": "Pinocchio", "genre": "Animation", "director": "Guillermo del Toro", "company": "Netflix"},
    {"name": "All Quiet on the Western Front", "genre": "War", "director": "Edward Berger", "company": "Netflix"},
    {"name": "The Gray Man", "genre": "Action", "director": "Anthony Russo", "company": "Netflix"},
    {"name": "Extraction", "genre": "Action", "director": "Sam Hargrave", "company": "Netflix"},
    {"name": "Extraction 2", "genre": "Action", "director": "Sam Hargrave", "company": "Netflix"},
    {"name": "Taxi Driver", "genre": "Crime", "director": "Martin Scorsese", "company": "Columbia Pictures"},
    {"name": "Goodfellas", "genre": "Crime", "director": "Martin Scorsese", "company": "Warner Bros."},
    {"name": "Gravity", "genre": "Sci-Fi", "director": "Alfonso Cuarón", "company": "Warner Bros."},
    {"name": "Children of Men", "genre": "Sci-Fi", "director": "Alfonso Cuarón", "company": "Universal Pictures"},
    {"name": "The Shape of Water", "genre": "Fantasy", "director": "Guillermo del Toro", "company": "Fox Searchlight"},
    {"name": "Pan's Labyrinth", "genre": "Fantasy", "director": "Guillermo del Toro", "company": "Warner Bros."},
    {"name": "Knives Out", "genre": "Mystery", "director": "Rian Johnson", "company": "Lionsgate"},
    {"name": "The Big Short", "genre": "Comedy", "director": "Adam McKay", "company": "Paramount Pictures"},
    {"name": "Avengers: Endgame", "genre": "Action", "director": "Anthony Russo", "company": "Marvel Studios"},
    {"name": "The Piano", "genre": "Drama", "director": "Jane Campion", "company": "Miramax"},
]


# ---------------------------------------------------------------------------
# Conexiones
# ---------------------------------------------------------------------------
@st.cache_resource
def conectar_firestore():
    """Cliente de Firestore a partir de la cuenta de servicio guardada en st.secrets.

    Acepta el JSON de la cuenta de servicio pegado tal cual (firebase_json)
    o sus campos como tabla TOML ([firebase]).
    """
    if "firebase_json" in st.secrets:
        info = json.loads(st.secrets["firebase_json"])
    else:
        info = dict(st.secrets["firebase"])
    credenciales = service_account.Credentials.from_service_account_info(info)
    return firestore.Client(credentials=credenciales, project=credenciales.project_id)


def conectar_postgres():
    """Conexión a PostgreSQL (Aiven) con la cadena guardada en st.secrets."""
    return psycopg2.connect(st.secrets["postgres"]["uri"])


db = conectar_firestore()


# ---------------------------------------------------------------------------
# Firestore: filmes
# ---------------------------------------------------------------------------
def inicializar_coleccion():
    """Inserta los filmes de ejemplo si la colección está vacía (solo la primera vez)."""
    coleccion = db.collection(COLECCION_FILMES)
    if not list(coleccion.limit(1).stream()):
        lote = db.batch()
        for filme in FILMES_INICIALES:
            lote.set(coleccion.document(), filme)
        lote.commit()


@st.cache_data(ttl=60)
def cargar_filmes() -> pd.DataFrame:
    """Lee todos los documentos de la colección `movies` en un DataFrame."""
    documentos = db.collection(COLECCION_FILMES).stream()
    filmes = [doc.to_dict() for doc in documentos]
    columnas = ["name", "genre", "director", "company"]
    return pd.DataFrame(filmes, columns=columnas)


def buscar_por_titulo(df: pd.DataFrame, texto: str) -> pd.DataFrame:
    """Filmes cuyo título contiene el texto, sin distinguir mayúsculas/minúsculas."""
    return df[df["name"].str.contains(texto, case=False, na=False, regex=False)]


def filtrar_por_director(df: pd.DataFrame, director: str) -> pd.DataFrame:
    """Filmes realizados por el director seleccionado."""
    return df[df["director"] == director]


def agregar_filme(name: str, genre: str, director: str, company: str):
    """Inserta un nuevo documento en la colección `movies`."""
    db.collection(COLECCION_FILMES).add(
        {"name": name, "genre": genre, "director": director, "company": company}
    )


# ---------------------------------------------------------------------------
# PostgreSQL: libro de visitas
# ---------------------------------------------------------------------------
def inicializar_tabla_visitas():
    """Crea la tabla `people` (email, comment) si todavía no existe."""
    with conectar_postgres() as conexion, conexion.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS people (
                id SERIAL PRIMARY KEY,
                email VARCHAR(150) NOT NULL,
                comment TEXT NOT NULL
            );
            """
        )


def registrar_comentario(email: str, comentario: str):
    """Guarda el comentario de un visitante en la tabla `people`."""
    with conectar_postgres() as conexion, conexion.cursor() as cursor:
        cursor.execute("INSERT INTO people (email, comment) VALUES (%s, %s);", (email, comentario))


def leer_comentarios() -> pd.DataFrame:
    """Devuelve todos los comentarios registrados."""
    with conectar_postgres() as conexion, conexion.cursor() as cursor:
        cursor.execute("SELECT email, comment FROM people ORDER BY id DESC;")
        return pd.DataFrame(cursor.fetchall(), columns=["email", "comment"])


# ---------------------------------------------------------------------------
# Arranque: dataset base
# ---------------------------------------------------------------------------
inicializar_coleccion()
inicializar_tabla_visitas()
filmes_df = cargar_filmes()

st.title("🎬 Netflix app")
st.write("Dashboard para consultar filmes guardados en Firestore y un libro de visitas en PostgreSQL.")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
# 1. Mostrar todos los filmes
mostrar_todos = st.sidebar.checkbox("Mostrar todos los filmes")

# 2. Búsqueda por título
st.sidebar.markdown("---")
titulo_buscado = st.sidebar.text_input("Título del filme")
boton_buscar = st.sidebar.button("Buscar filmes")

# 3. Filtro por director
st.sidebar.markdown("---")
director_elegido = st.sidebar.selectbox("Seleccionar director", sorted(filmes_df["director"].dropna().unique()))
boton_director = st.sidebar.button("Filtrar director")

# 4. Formulario para un nuevo filme
st.sidebar.markdown("---")
st.sidebar.subheader("Nuevo filme")
with st.sidebar.form("form_filme", clear_on_submit=True):
    nuevo_nombre = st.text_input("Name")
    nuevo_genero = st.text_input("Genre")
    nuevo_director = st.text_input("Director")
    nueva_compania = st.text_input("Company")
    enviar_filme = st.form_submit_button("Crear nuevo filme")

# 5. Libro de visitas
st.sidebar.markdown("---")
st.sidebar.subheader("Libro de visitas")
with st.sidebar.form("form_visitas", clear_on_submit=True):
    email_visitante = st.text_input("Email")
    comentario_visitante = st.text_area("Comentario")
    enviar_comentario = st.form_submit_button("Enviar comentario")
ver_comentarios = st.sidebar.button("Ver comentarios de visitantes")

# ---------------------------------------------------------------------------
# Área principal
# ---------------------------------------------------------------------------
if mostrar_todos:
    st.header("Todos los filmes")
    st.dataframe(filmes_df, width="stretch", hide_index=True)
    st.caption(f"Total de filmes: {len(filmes_df)}")

if boton_buscar:
    if titulo_buscado.strip():
        resultado = buscar_por_titulo(filmes_df, titulo_buscado.strip())
        st.header(f"Filmes que contienen «{titulo_buscado.strip()}»")
        st.dataframe(resultado, width="stretch", hide_index=True)
        st.caption(f"Total de filmes encontrados: {len(resultado)}")
    else:
        st.sidebar.warning("Escribe un título para buscar.")

if boton_director:
    resultado = filtrar_por_director(filmes_df, director_elegido)
    st.header(f"Filmes de {director_elegido}")
    st.dataframe(resultado, width="stretch", hide_index=True)
    st.write(f"**Total de filmes encontrados: {len(resultado)}**")

if enviar_filme:
    if all(campo.strip() for campo in [nuevo_nombre, nuevo_genero, nuevo_director, nueva_compania]):
        agregar_filme(nuevo_nombre.strip(), nuevo_genero.strip(), nuevo_director.strip(), nueva_compania.strip())
        cargar_filmes.clear()
        st.sidebar.success(f"Filme «{nuevo_nombre.strip()}» agregado a Firestore.")
    else:
        st.sidebar.error("Completa los cuatro campos del filme.")

if enviar_comentario:
    if email_visitante.strip() and comentario_visitante.strip():
        registrar_comentario(email_visitante.strip(), comentario_visitante.strip())
        st.sidebar.success("¡Gracias! Tu comentario quedó registrado.")
    else:
        st.sidebar.error("Escribe tu email y tu comentario.")

if ver_comentarios:
    st.header("Comentarios de los visitantes")
    st.dataframe(leer_comentarios(), width="stretch", hide_index=True)
