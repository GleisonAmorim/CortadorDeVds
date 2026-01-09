from flask import Flask, render_template, request, send_from_directory, jsonify
import os
import threading
import mimetypes
from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
from moviepy.editor import VideoFileClip

app = Flask(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
CLIPS_FOLDER = os.path.join(BASE_DIR, "clips")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CLIPS_FOLDER, exist_ok=True)

progress_status = {
    "running": False,
    "percent": 0
}

# ===============================
# UTILIDADES
# ===============================

def time_to_seconds(t):
    parts = list(map(int, t.split(":")))
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return None


def format_time(seconds):
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}-{m:02d}-{s:02d}"  # Windows-safe


# ===============================
# ROTAS
# ===============================
@app.route("/")
def login():
    return render_template("login.html")

@app.route("/cortador")
def cortador():
    return render_template("index.html")  # sua tela do upload



@app.route("/upload", methods=["POST"])
def upload():
    video = request.files.get("video")
    if not video:
        return jsonify({"error": "Nenhum vídeo enviado"}), 400

    path = os.path.join(UPLOAD_FOLDER, video.filename)
    video.save(path)

    return jsonify({"video": video.filename})


# ===============================
# CORTE AUTOMÁTICO
# ===============================

def generate_clips_async(video_path):
    global progress_status

    # LIMPA CLIPES ANTIGOS
    for f in os.listdir(CLIPS_FOLDER):
        try:
            os.remove(os.path.join(CLIPS_FOLDER, f))
        except:
            pass

    clip = VideoFileClip(video_path)
    duration = int(clip.duration)
    clip.close()

    total = (duration + 59) // 60
    progress_status["running"] = True
    progress_status["percent"] = 0

    for i in range(total):
        start = i * 60
        end = min(start + 60, duration)

        start_fmt = format_time(start)
        end_fmt = format_time(end)

        filename = f"Clipe_{i+1}_{start_fmt}_ate_{end_fmt}.mp4"
        out_path = os.path.join(CLIPS_FOLDER, filename)

        ffmpeg_extract_subclip(
            video_path,
            start,
            end,
            targetname=out_path
        )

        progress_status["percent"] = int(((i + 1) / total) * 100)

    progress_status["running"] = False




@app.route("/auto_cut", methods=["POST"])
def auto_cut():
    video = request.json["video"]
    video_path = os.path.join(UPLOAD_FOLDER, video)

    threading.Thread(
        target=generate_clips_async,
        args=(video_path,),
        daemon=True
    ).start()

    return jsonify({"status": "started"})


# ===============================
# CORTE MANUAL
# ===============================

@app.route("/manual_cut", methods=["POST"])
def manual_cut():
    data = request.json

    start = time_to_seconds(data["start"])
    end = time_to_seconds(data["end"])
    video = data["video"]

    if start is None or end is None or end <= start:
        return jsonify({"error": "Intervalo inválido"}), 400

    start_fmt = format_time(start)
    end_fmt = format_time(end)

    filename = f"Manual_{start_fmt}_ate_{end_fmt}.mp4"
    out_path = os.path.join(CLIPS_FOLDER, filename)

    ffmpeg_extract_subclip(
        os.path.join(UPLOAD_FOLDER, video),
        start,
        end,
        targetname=out_path
    )

    return jsonify({"clip": filename})


# ===============================
# PROGRESSO
# ===============================

@app.route("/progress")
def progress():
    return jsonify(progress_status)


# ===============================
# LISTAGEM
# ===============================

@app.route("/clips")
def list_clips():
    files = os.listdir(CLIPS_FOLDER)

    def extract_index(name):
        # Esperado: Clipe_12_00-11-00_ate_00-12-00.mp4
        try:
            return int(name.split("_")[1])
        except:
            return 9999  # joga lixo pro final

    files.sort(key=extract_index)
    return jsonify(files)


# ===============================
# STREAM PARA <video>
# ===============================

@app.route("/stream/<path:name>")
def stream(name):
    path = os.path.join(CLIPS_FOLDER, name)

    if not os.path.exists(path):
        return "Arquivo não encontrado", 404

    mime, _ = mimetypes.guess_type(path)
    return send_from_directory(
        CLIPS_FOLDER,
        name,
        mimetype=mime,
        as_attachment=False
    )


# ===============================
# DOWNLOAD
# ===============================

@app.route("/download/<path:name>")
def download(name):
    return send_from_directory(
        CLIPS_FOLDER,
        name,
        as_attachment=True
    )


# =========================
# EXECUÇÃO DA APLICAÇÃO
# =========================
# Este bloco garante que o servidor Flask só será iniciado
# quando este arquivo for executado diretamente
# (e não quando for importado por outro arquivo)
if __name__ == '__main__':

    # Define a porta do servidor:
    # - Usa a variável de ambiente PORT (caso exista)
    # - Caso contrário, utiliza a porta padrão 5000
    port = int(os.environ.get('PORT', 5000))

    # Inicia o servidor Flask
    # host='0.0.0.0' permite acesso externo (ex: rede/local ou deploy)
    # debug=True ativa mensagens de erro detalhadas (apenas para desenvolvimento)
    app.run(host='0.0.0.0', port=port, debug=True)
    #app.run(debug=True) #para funcionar localmente ative essa linha e comenteas linhas acima  #app.run(host='0.0.0.0', port=port, debug=True) e #port = int(os.environ.get('PORT', 5000))
