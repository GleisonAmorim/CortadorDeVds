let currentVideo = null;

// UPLOAD
function uploadVideo() {
    const file = document.getElementById("video").files[0];
    if (!file) {
        alert("Selecione um vídeo");
        return;
    }

    currentVideo = null;
    document.getElementById("uploadProgress").value = 0;

    const formData = new FormData();
    formData.append("video", file);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/upload");

    xhr.upload.onprogress = e => {
        if (e.lengthComputable) {
            document.getElementById("uploadProgress").value =
                (e.loaded / e.total) * 100;
        }
    };

    xhr.onload = () => {
        const data = JSON.parse(xhr.responseText);
        currentVideo = data.video;
    };

    xhr.send(formData);
}

// CORTE AUTOMÁTICO
function autoCut() {
    if (!currentVideo) {
        alert("Aguarde o upload finalizar");
        return;
    }

    fetch("/auto_cut", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video: currentVideo })
    });

    pollProgress();
}

// PROGRESSO DOS CORTES
function pollProgress() {
    const interval = setInterval(() => {
        fetch("/progress")
            .then(r => r.json())
            .then(data => {
                document.getElementById("cutProgress").value = data.percent;

                if (!data.running && data.percent === 100) {
                    clearInterval(interval);
                    loadClips();
                }
            });
    }, 1000);
}

// LISTA DE CLIPS COM MINI PLAYER
function loadClips() {
    fetch("/clips")
        .then(r => r.json())
        .then(files => {
            const container = document.getElementById("clips");
            container.innerHTML = "";

            files.forEach(name => {
                const div = document.createElement("div");
                div.style.border = "1px solid #ccc";
                div.style.padding = "8px";
                div.style.width = "220px";

                div.innerHTML = `
                    <video src="/stream/${name}" controls width="200"></video>
                    <br>
                    <input type="checkbox" class="clipCheck" value="${name}">
                    ${name}
                `;

                container.appendChild(div);
            });
        });
}

// DOWNLOAD DOS SELECIONADOS
function downloadSelected() {
    const selected = document.querySelectorAll(".clipCheck:checked");

    if (selected.length === 0) {
        alert("Nenhum vídeo selecionado");
        return;
    }

    selected.forEach(cb => {
        window.open(`/download/${cb.value}`, "_blank");
    });
}

// CORTE MANUAL
function manualCut() {
    if (!currentVideo) {
        alert("Faça upload primeiro");
        return;
    }

    fetch("/manual_cut", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            video: currentVideo,
            start: document.getElementById("start").value,
            end: document.getElementById("end").value
        })
    })
        .then(() => loadClips());
}
