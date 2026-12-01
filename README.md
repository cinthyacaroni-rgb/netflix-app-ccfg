# 🎬 Netflix app — Dashboard de filmes

Reto *Construcción y despliegue en producción de un dashboard interactivo para visualizar datos de filmes*
**Autora:** Cinthya Caroni Flores Gallegos

Dashboard en **Streamlit** que consulta la colección `movies` de **Firestore** y guarda un libro de visitas en **PostgreSQL** (Aiven).

## Funcionalidades
| Sidebar | Qué hace |
|---|---|
| Checkbox *Mostrar todos los filmes* | Muestra un header y el DataFrame completo leído de Firestore |
| Texto + botón *Buscar filmes* | Búsqueda por título tipo "que contenga", sin distinguir mayúsculas/minúsculas |
| Selectbox + botón *Filtrar director* | Llama a `filtrar_por_director()` y muestra los filmes y el total encontrado |
| Formulario *Nuevo filme* | Inserta un documento (name, genre, director, company) en `movies` |
| Formulario *Libro de visitas* | Inserta email y comentario en la tabla `people` de la base `guests` |
| Botón *Ver comentarios* | Muestra los comentarios guardados en PostgreSQL |

Al arrancar por primera vez, la app inserta 22 filmes de ejemplo si la colección está vacía y crea la tabla `people` si no existe.

## Estructura
```
streamlit_app.py               # aplicación
requirements.txt               # dependencias
.streamlit/secrets.example.toml  # plantilla de credenciales (sin datos reales)
```

## Ejecutar en local
```bash
pip install -r requirements.txt
cp .streamlit/secrets.example.toml .streamlit/secrets.toml   # y llenar con datos reales
streamlit run streamlit_app.py
```

## Despliegue
Streamlit Community Cloud → *New app* → este repositorio, archivo `streamlit_app.py` → pegar las credenciales en **Settings › Secrets**.
