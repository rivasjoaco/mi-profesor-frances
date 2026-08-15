import streamlit as st
from audio_recorder_streamlit import audio_recorder
from openai import OpenAI
import tempfile
import os
import json

# -- CONFIGURACIÓN VISUAL --
st.set_page_config(page_title="Entrenador de Francés", page_icon="🇫🇷", layout="centered")
st.title("🇫🇷 Entrenador Dinámico de Francés")
st.write("Generador infinito de situaciones y frases para trabajar en Francia.")

# -- FUNCIONES CREADORAS DE CONTENIDO (IA) --
# Estas funciones le piden a OpenAI que invente contenido en formato JSON

def generar_mision(cliente):
    instruccion = """Sos un creador de ejercicios. Inventá una situación de rol muy breve para un empleado nuevo argentino que hace trabajos simples en Francia (cosecha, fábrica, mozo, limpieza). Devolvé un JSON con: 'contexto' (ej. Estás en la fábrica) y 'objetivo' (ej. Pedir guantes nuevos). Todo en español."""
    respuesta = cliente.chat.completions.create(
        model="gpt-4o-mini", response_format={"type": "json_object"},
        messages=[{"role": "system", "content": instruccion}]
    )
    return json.loads(respuesta.choices[0].message.content)

def generar_frase_shadow(cliente):
    instruccion = """Inventá una frase muy útil y corta de supervivencia laboral en Francia. Devolvé un JSON con: 'frances' (la frase) y 'espanol' (la traducción)."""
    respuesta = cliente.chat.completions.create(
        model="gpt-4o-mini", response_format={"type": "json_object"},
        messages=[{"role": "system", "content": instruccion}]
    )
    return json.loads(respuesta.choices[0].message.content)

def generar_frase_ciega(cliente):
    instruccion = """Inventá una oración corta y simple en francés para un entorno laboral. Elegí UNA palabra clave de esa oración. Devolvé un JSON con: 'oracion_completa', 'palabra_oculta', 'oracion_incompleta' (reemplazando la palabra por '____'), y 'traduccion_espanol' (traducción de la oración completa)."""
    respuesta = cliente.chat.completions.create(
        model="gpt-4o-mini", response_format={"type": "json_object"},
        messages=[{"role": "system", "content": instruccion}]
    )
    return json.loads(respuesta.choices[0].message.content)


# -- AUTENTICACIÓN --
api_key = st.text_input("🔑 Ingresá tu API Key de OpenAI para empezar", type="password")

if api_key:
    client = OpenAI(api_key=api_key)
    
    # INICIALIZAR LA MEMORIA (Session State)
    # Esto asegura que el contenido no cambie mientras estás grabando el audio
    if 'mision_actual' not in st.session_state:
        st.session_state.mision_actual = generar_mision(client)
    if 'shadow_actual' not in st.session_state:
        st.session_state.shadow_actual = generar_frase_shadow(client)
    if 'ciega_actual' not in st.session_state:
        st.session_state.ciega_actual = generar_frase_ciega(client)

    # -- PESTAÑAS --
    tab1, tab2, tab3 = st.tabs(["🗣️ Misión de Trabajo", "🪞 Shadowing", "🎧 Escucha Ciega"])
    
    # ==========================================
    # PESTAÑA 1: MISIONES Y ROLES
    # ==========================================
    with tab1:
        st.header("Misión: Situación Laboral")
        
        # Botón para generar nueva misión
        if st.button("✨ Generar otra situación", key="btn_mision"):
            with st.spinner("Creando escenario..."):
                st.session_state.mision_actual = generar_mision(client)
            st.rerun()

        datos_mision = st.session_state.mision_actual
        st.info(f"📍 **Contexto:** {datos_mision['contexto']}")
        st.warning(f"🎯 **Tu objetivo:** {datos_mision['objetivo']}")
        
        st.write("Apretá el micrófono, cumplí tu objetivo en francés y yo te respondo:")
        audio_mision = audio_recorder(text="Hablar", key="rec_mision")
        
        if audio_mision:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                f.write(audio_mision)
                temp_path = f.name
            
            with st.spinner("Evaluando tu respuesta..."):
                with open(temp_path, "rb") as f:
                    transcripcion = client.audio.transcriptions.create(model="whisper-1", file=f, language="fr")
                texto_usuario = transcripcion.text
                st.write(f"🗣️ **Dijiste:** {texto_usuario}")
                
                respuesta_ia = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": f"Sos un jefe en Francia. El usuario debe cumplir este objetivo: {datos_mision['objetivo']}. Respondé en francés de forma muy corta. Si no cumplió el objetivo o cometió errores, corregilo en español al final."},
                        {"role": "user", "content": texto_usuario}
                    ]
                )
                texto_jefe = respuesta_ia.choices[0].message.content
                st.success(f"👷‍♂️ **Jefe:** {texto_jefe}")
                
                # Hablar la respuesta
                respuesta_audio = client.audio.speech.create(model="tts-1", voice="onyx", input=texto_jefe)
                respuesta_audio.stream_to_file("jefe.mp3")
                st.audio("jefe.mp3", format="audio/mp3", autoplay=True)
                
            os.remove(temp_path)

    # ==========================================
    # PESTAÑA 2: SHADOWING (El Espejo)
    # ==========================================
    with tab2:
        st.header("Modo Espejo: Frases Infinitas")
        
        if st.button("✨ Dame otra frase de supervivencia", key="btn_shadow"):
            with st.spinner("Inventando frase..."):
                st.session_state.shadow_actual = generar_frase_shadow(client)
            st.rerun()
            
        datos_shadow = st.session_state.shadow_actual
        st.write(f"**Significado:** {datos_shadow['espanol']}")
        st.markdown(f"### *{datos_shadow['frances']}*")
        
        if st.button("🔊 Escuchar Nativo"):
            with st.spinner("Generando audio..."):
                audio_nativo = client.audio.speech.create(model="tts-1", voice="alloy", input=datos_shadow['frances'])
                audio_nativo.stream_to_file("nativo.mp3")
                st.audio("nativo.mp3", format="audio/mp3", autoplay=True)
        
        st.write("Tu turno:")
        audio_shadow = audio_recorder(text="Grabar mi versión", key="rec_shadow")
        
        if audio_shadow:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                f.write(audio_shadow)
                temp_path2 = f.name
                
            with st.spinner("Escuchando..."):
                with open(temp_path2, "rb") as f:
                    transcripcion2 = client.audio.transcriptions.create(model="whisper-1", file=f, language="fr")
                texto_tuyo = transcripcion2.text
                st.info(f"🎙️ **Whisper entendió:** {texto_tuyo}")
            os.remove(temp_path2)

    # ==========================================
    # PESTAÑA 3: ESCUCHA CIEGA
    # ==========================================
    with tab3:
        st.header("Entrenar el Oído")
        
        if st.button("✨ Generar nueva prueba de audio", key="btn_ciega"):
            with st.spinner("Creando ejercicio..."):
                st.session_state.ciega_actual = generar_frase_ciega(client)
            st.rerun()
            
        datos_ciega = st.session_state.ciega_actual
        
        if st.button("🔊 Escuchar frase misteriosa"):
            with st.spinner("Cargando..."):
                audio_ciego = client.audio.speech.create(model="tts-1", voice="nova", input=datos_ciega['oracion_completa'])
                audio_ciego.stream_to_file("ciego.mp3")
                st.audio("ciego.mp3", format="audio/mp3", autoplay=True)
        
        st.markdown(f"### {datos_ciega['oracion_incompleta']}")
        st.write(f"*(Ayuda - Significado completo: {datos_ciega['traduccion_espanol']})*")
        
        respuesta_usuario = st.text_input("Escribí la palabra que falta acá:")
        
        if st.button("Verificar"):
            # Limpiamos espacios y pasamos todo a minúsculas para comparar bien
            palabra_correcta = datos_ciega['palabra_oculta'].lower().strip()
            palabra_ingresada = respuesta_usuario.lower().strip()
            
            if palabra_correcta in palabra_ingresada or palabra_ingresada in palabra_correcta:
                st.success(f"¡Excelente! La palabra era **{palabra_correcta}**.")
            else:
                st.error(f"Casi. La palabra correcta era **{palabra_correcta}**. ¡Volvé a escuchar el audio!")

else:
    st.warning("👈 Poné tu API Key arriba para encender el motor de IA.")