"""Transcrição de áudio para texto (local, via faster-whisper).

Uso web:  python app.py            -> http://127.0.0.1:5000
Uso CLI:  python app.py arquivo.mp3 [--modelo large-v3-turbo] [--idioma pt]
"""
import argparse
import os
import sys
import tempfile
import time
from functools import lru_cache

from faster_whisper import WhisperModel

from erros import CATALOGO, classificar

MODELOS = ["tiny", "base", "small", "medium", "large-v3-turbo", "large-v3"]
MODELO_PADRAO = "large-v3-turbo"  # quase tão preciso quanto o large-v3, porém muito mais rápido; use large-v3 para a máxima precisão


@lru_cache(maxsize=2)
def carregar_modelo(nome: str) -> WhisperModel:
    # CPU por padrão (funciona em qualquer máquina). Para GPU NVIDIA com CUDA: WHISPER_DEVICE=cuda
    device = os.environ.get("WHISPER_DEVICE", "cpu")
    return WhisperModel(nome, device=device, compute_type="int8" if device == "cpu" else "float16")


def transcrever(caminho: str, modelo: str = MODELO_PADRAO, idioma: str | None = None):
    segs, info = carregar_modelo(modelo).transcribe(
        caminho, language=idioma or None, vad_filter=True
    )
    lista = [{"inicio": s.start, "fim": s.end, "texto": s.text.strip()} for s in segs]
    return {
        "idioma": info.language,
        "duracao": info.duration,
        "texto": " ".join(s["texto"] for s in lista),
        "segmentos": lista,
    }


def ts(t: float) -> str:
    h, r = divmod(int(t), 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def main_cli(args):
    r = transcrever(args.arquivo, args.modelo, args.idioma)
    print(r["texto"])
    out = os.path.splitext(args.arquivo)[0] + ".txt"
    with open(out, "w", encoding="utf-8") as f:
        f.write(r["texto"])
    print(f"\n[salvo em {out}]", file=sys.stderr)


def main_web(dev=False):
    from flask import Flask, jsonify, render_template_string, request

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024

    @app.get("/")
    def index():
        return render_template_string(HTML, modelos=MODELOS, padrao=MODELO_PADRAO, dev=dev, erros=CATALOGO, erro_inicial=None)

    @app.errorhandler(404)
    def nao_encontrado(_):
        return render_template_string(HTML, modelos=MODELOS, padrao=MODELO_PADRAO, dev=dev, erros=CATALOGO, erro_inicial="nao_encontrado"), 404

    @app.errorhandler(413)
    def grande_demais(_):
        return jsonify(tipo="grande_demais", erro="Arquivo acima de 500 MB."), 413

    @app.get("/__versao")
    def versao():
        return jsonify(v=VERSAO)

    @app.post("/transcrever")
    def rota():
        f = request.files.get("audio")
        if not f or not f.filename:
            return jsonify(tipo="sem_arquivo", erro="Nenhum arquivo enviado."), 400
        suf = os.path.splitext(f.filename)[1] or ".audio"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suf) as tmp:
            f.save(tmp.name)
        try:
            r = transcrever(
                tmp.name,
                request.form.get("modelo", MODELO_PADRAO),
                request.form.get("idioma") or None,
            )
            for s in r["segmentos"]:
                s["inicio"], s["fim"] = ts(s["inicio"]), ts(s["fim"])
            return jsonify(r)
        except Exception as e:
            return jsonify(tipo=classificar(e), erro=f"{type(e).__name__}: {e}"), 500
        finally:
            os.unlink(tmp.name)

    # --dev: reinicia o servidor ao salvar o app.py e recarrega a página aberta
    app.run(host="127.0.0.1", port=5000, use_reloader=dev)


VERSAO = str(time.time())  # muda a cada reinício do servidor (usado no --dev)

HTML = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Transcritor de Áudio</title>
<script>document.documentElement.dataset.tema=localStorage.getItem('tema')||(matchMedia('(prefers-color-scheme: light)').matches?'claro':'escuro')</script>
<style>
:root{--bg:#0f1012;--linha:#3a3d43;--txt:#ffffff;--mut:#d0d3d9;--acc:#8ff0bd;--accink:#04140b;--trac:#6b7078;--err:#ff9b8a}
[data-tema=claro]{--bg:#fff;--linha:#c9cdd3;--txt:#05070a;--mut:#2f353c;--acc:#0f6b41;--accink:#fff;--trac:#7c838b;--err:#b3261e}
*{box-sizing:border-box}
body{margin:0;font-size:16px;font-weight:450;-webkit-font-smoothing:antialiased;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--txt)}
button,select{font:inherit;color:inherit}
.app{display:flex;flex-wrap:wrap;min-height:calc(100vh - 52px)}
aside{flex:1 1 320px;max-width:360px;min-width:280px;border-right:1px solid var(--linha);display:flex;flex-direction:column}
main{flex:999 1 480px;min-width:0;display:flex;flex-direction:column}
.bloco{padding:24px;border-bottom:1px solid var(--linha)}
.topo{display:flex;align-items:center;justify-content:space-between;gap:10px}
.marca{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px}
.rot{font-size:13px;font-weight:700;color:var(--mut);letter-spacing:.08em;text-transform:uppercase;margin-bottom:12px}
#drop{font-size:17px;font-weight:500;border:1px dashed var(--trac);border-radius:6px;padding:28px 16px;text-align:center;cursor:pointer}
#drop.over{border-color:var(--acc);background:color-mix(in srgb,var(--acc) 10%,transparent)}
#drop small{display:block;margin-top:6px;font-size:14px;color:var(--mut)}
#nome{margin-top:12px;font-size:15px;color:var(--mut);word-break:break-all;min-height:1em}
label{display:block;font-size:15px;font-weight:500;color:var(--mut);margin-bottom:8px}
.campo+.campo{margin-top:20px}
select{width:100%;height:44px;background:var(--bg);border:1px solid var(--trac);border-radius:6px;padding:0 12px;font-size:16px}
.btn{height:44px;padding:0 16px;background:transparent;border:1px solid var(--trac);border-radius:6px;font-size:15px;font-weight:600;cursor:pointer}
.btn:hover{border-color:var(--mut)}
#go{width:100%;height:48px;background:var(--acc);color:var(--accink);border:0;border-radius:6px;font-size:17px;font-weight:700;cursor:pointer}
#go:disabled{opacity:.4;cursor:not-allowed}
.acoes .btn{transition:background-color .18s ease,border-color .18s ease,transform .12s ease}
.acoes .btn:not(:disabled):hover{background:color-mix(in srgb,#000 12%,var(--bg));border-color:var(--txt)}
.acoes .btn:not(:disabled):active{transform:scale(.96)}
.btn:disabled{opacity:.4;cursor:not-allowed}
#aviso{position:fixed;z-index:20;right:24px;bottom:24px;display:flex;align-items:center;gap:10px;max-width:calc(100vw - 48px);padding:12px 18px;border-radius:8px;background:var(--txt);color:var(--bg);font-size:15px;font-weight:600;box-shadow:0 8px 24px rgba(0,0,0,.3);opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .22s ease,transform .22s ease,visibility 0s linear .22s}
#aviso.on{opacity:1;visibility:visible;transform:none;transition:opacity .22s ease,transform .22s ease,visibility 0s}
#aviso i{flex:none;width:10px;height:10px;border-radius:50%;background:#3ddc84}
#aviso.erro i{background:#ff4d4f}
.btn:disabled:hover{border-color:var(--trac)}
.rodape{padding:24px;margin-top:auto}
.rodape p{margin:12px 0 0;font-size:14px;color:var(--mut);text-align:center}
.barra{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;padding:16px 32px;min-height:72px;border-bottom:1px solid var(--linha)}
#status{font-size:16px;font-weight:500;color:var(--txt)}
.acoes{display:flex;gap:8px}
.sec{padding:32px;border-bottom:1px solid var(--linha)}
#texto{width:100%;min-height:200px;resize:vertical;background:transparent;border:0;outline:0;color:var(--txt);font-family:inherit;font-size:16px;font-weight:inherit;line-height:1.6;padding:0}
#seg div{display:flex;gap:24px;padding:14px 0;border-bottom:1px solid var(--linha);font-size:16px}
#seg div:last-child{border-bottom:0}
#seg b{flex:0 0 84px;color:var(--acc);font:600 15px ui-monospace,Consolas,monospace}
.vazio{color:var(--mut);font-size:16px}
.area{position:relative;flex:1;display:flex;flex-direction:column}
.area>.sec:last-of-type{flex:1}
.carga{position:absolute;inset:0;z-index:5;display:grid;place-items:center;background:rgba(0,0,0,.6);opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s linear .25s}
.carregando .carga{opacity:1;visibility:visible;transition:opacity .25s ease,visibility 0s}
.carga-i{position:relative}
.carga-i span{position:absolute;top:calc(100% + 6px);left:50%;transform:translateX(-50%);white-space:nowrap;color:#fff;font-size:11px;font-weight:500;letter-spacing:.04em}
.loader{width:90px;height:14px;box-shadow:0 3px 0 #fff;background:linear-gradient(#fff 0 0) center/2px 100% no-repeat;display:grid}
.loader:before,.loader:after{content:"";grid-area:1/1;background:repeating-linear-gradient(90deg,#ff4d4f 0 14px,#0000 0 100%) 0 0/calc(100%/4) 100%;clip-path:inset(0 50% 0 0);animation:l2 1s infinite linear}
.loader:before{background:radial-gradient(circle 7px at 7px 50%,#3ddc84 92%,#0000) 0 0/calc(100%/4) 100%;clip-path:inset(0 0 0 50%)}
@keyframes l2{100%{background-position:calc(100%/3) 0}}
.nota{display:flex;flex-direction:column;position:fixed;z-index:10;top:16px;left:20px;width:520px;max-height:calc(100vh - 32px);background:var(--bg);border:1px solid var(--trac);border-radius:12px;box-shadow:0 16px 48px rgba(0,0,0,.35);text-transform:none;letter-spacing:0;font-weight:450;color:var(--txt);font-size:14px;line-height:1.5;overflow:hidden;opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .22s ease,transform .22s ease,visibility 0s linear .22s}
.info.aberto .nota{opacity:1;visibility:visible;transform:none;transition:opacity .22s ease,transform .22s ease,visibility 0s}
#velo{position:fixed;inset:0;z-index:9;background:rgba(0,0,0,.42);opacity:0;visibility:hidden;pointer-events:none;transition:opacity .22s ease,visibility 0s linear .22s}
.esc #velo{opacity:1;visibility:visible;transition:opacity .22s ease,visibility 0s}
.nota-c{display:flex;align-items:center;gap:8px;padding:14px 18px;font-size:15px;font-weight:700;border-bottom:1px solid var(--linha);flex:none}
.nota-corpo{overflow:auto;padding:12px;display:flex;flex-direction:column;gap:10px}
.nota .bl{border:1px solid var(--linha);border-radius:8px;padding:14px;background:color-mix(in srgb,var(--txt) 4%,transparent)}
.nota h4{margin:0 0 6px;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
.nota .bl>p{margin:0;color:var(--mut)}
.nota .mods{list-style:none;margin:12px 0 0;padding:0;border-top:1px solid var(--linha)}
.nota .mods li{display:grid;grid-template-columns:132px 1fr;gap:12px;padding:10px 0;border-bottom:1px solid var(--linha)}
.nota .mods li:last-child{border-bottom:0;padding-bottom:0}
.nota code{white-space:nowrap;align-self:start;justify-self:start;font:600 12px ui-monospace,Consolas,monospace;padding:2px 8px;border:1px solid var(--trac);border-radius:999px}
.nota li.rec code{border-color:var(--acc);color:var(--acc)}
.nota .mods span{color:var(--mut)}
@media (prefers-reduced-motion:reduce){.nota,.info-b,#velo{transition:none}}
.mudando-tema,.mudando-tema *,.mudando-tema *::before,.mudando-tema *::after{transition:background-color .4s ease,color .4s ease,border-color .4s ease,box-shadow .4s ease,fill .4s ease,stroke .4s ease!important}
@media (prefers-reduced-motion:reduce){.mudando-tema,.mudando-tema *{transition:none!important}}
.rodape-pg{height:52px;display:flex;justify-content:center;align-items:center;background:var(--bg);border-top:1px solid var(--linha)}
.link{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 12px;color:var(--txt);font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;letter-spacing:.01em;text-decoration:none;transition:color .18s ease}
.link:hover{color:var(--acc)}
.link:focus-visible{outline:2px solid var(--acc);outline-offset:2px;border-radius:4px}
#priv{padding:0;border:1px solid var(--trac);border-radius:12px;background:var(--bg);color:var(--txt);width:min(780px,calc(100vw - 32px));max-height:calc(100vh - 48px);box-shadow:0 16px 48px rgba(0,0,0,.35);opacity:0;transform:translateY(10px);transition:opacity .22s ease,transform .22s ease}
#priv.on{opacity:1;transform:none}
#priv::backdrop{background:rgba(0,0,0,.5);opacity:0;transition:opacity .22s ease}
#priv.on::backdrop{opacity:1}
#priv[open]{display:flex;flex-direction:column}
.priv-c{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:18px 24px;border-bottom:1px solid var(--linha);flex:none}
.priv-c h2{margin:0;font-size:18px;font-weight:700}
.priv-x{all:unset;box-sizing:border-box;cursor:pointer;flex:none;width:44px;height:44px;display:grid;place-items:center;border:1px solid var(--trac);border-radius:6px;transition:background-color .18s ease,border-color .18s ease}
.priv-x:hover{background:color-mix(in srgb,#000 12%,var(--bg));border-color:var(--txt)}
.priv-x:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.priv-t{overflow:auto;padding:8px 24px 24px;font-size:15px;line-height:1.7}
.priv-t section{padding:20px 0;border-bottom:1px solid var(--linha)}
.priv-t section:last-of-type{border-bottom:0}
.priv-t h3{margin:0 0 10px;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
.priv-t p{margin:0 0 10px;color:var(--txt)}
.priv-t p:last-child{margin-bottom:0}
.priv-t ul{margin:0 0 10px;padding-left:22px}
.priv-t li{margin-bottom:6px}
.priv-t .data{margin-top:8px;font-size:13px;color:var(--mut)}
@media (prefers-reduced-motion:reduce){ #priv,#priv::backdrop{transition:none}}
select.oculto{display:none}
.cs{position:relative}
.cs-b{all:unset;box-sizing:border-box;width:100%;height:44px;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:0 12px;background:var(--bg);color:var(--txt);border:1px solid var(--trac);border-radius:6px;font-size:16px;cursor:pointer;transition:border-color .18s ease}
.cs-b:hover{border-color:var(--txt)}
.cs-b:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.cs-b>span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cs-b svg{flex:none;transition:transform .2s ease}
.cs.aberto .cs-b svg{transform:rotate(180deg)}
.cs-l{position:absolute;z-index:6;left:0;right:0;top:calc(100% + 6px);margin:0;padding:4px;list-style:none;max-height:340px;overflow:auto;scrollbar-width:none;background:var(--bg);border:1px solid var(--trac);border-radius:8px;box-shadow:0 12px 32px rgba(0,0,0,.28);opacity:0;visibility:hidden;transform:translateY(-4px);transition:opacity .18s ease,transform .18s ease,visibility 0s linear .18s}
.cs.aberto .cs-l{opacity:1;visibility:visible;transform:none;transition:opacity .18s ease,transform .18s ease,visibility 0s}
.cs.acima .cs-l{top:auto;bottom:calc(100% + 6px);transform:translateY(4px)}
.cs.acima.aberto .cs-l{transform:none}
.cs-l::-webkit-scrollbar{display:none}
.cs-l li{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:44px;padding:0 12px;border-radius:6px;font-size:16px;cursor:pointer}
.cs-l li.ativo{background:color-mix(in srgb,var(--txt) 9%,transparent)}
.cs-l li svg{flex:none;opacity:0;color:var(--acc)}
.cs-l li[aria-selected=true]{font-weight:700}
.cs-l li[aria-selected=true] svg{opacity:1}
@media (prefers-reduced-motion:reduce){.cs-l,.cs-b svg{transition:none}}
.tg{all:unset;box-sizing:border-box;position:relative;flex:none;width:76px;height:40px;border-radius:999px;background:#b3b3b3;cursor:pointer;overflow:hidden;transition:background-color .4s ease}
[data-tema=escuro] .tg{background:#3a3d43}
.tg:focus-visible{outline:2px solid var(--acc);outline-offset:3px}
.tg-b{position:absolute;top:4px;left:4px;width:32px;height:32px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25);transition:left .4s cubic-bezier(.4,0,.2,1),width .15s ease}
[data-tema=escuro] .tg-b{left:calc(100% - 36px)}
.tg:active .tg-b{width:38px}
[data-tema=escuro] .tg:active .tg-b{left:calc(100% - 42px)}
.tg svg{position:absolute;top:10px;width:20px;height:20px;color:#fff;transition:opacity .3s ease,transform .45s cubic-bezier(.4,0,.2,1)}
.tg-sol{right:10px;opacity:1;transform:rotate(0) scale(1)}
.tg-lua{left:10px;opacity:0;transform:rotate(-70deg) scale(.5)}
[data-tema=escuro] .tg-sol{opacity:0;transform:rotate(70deg) scale(.5)}
[data-tema=escuro] .tg-lua{opacity:1;transform:rotate(0) scale(1)}
.mudando-tema .tg,.mudando-tema .tg *{transition:background-color .4s ease,left .4s cubic-bezier(.4,0,.2,1),width .15s ease,opacity .3s ease,transform .45s cubic-bezier(.4,0,.2,1)!important}
@media (prefers-reduced-motion:reduce){.tg,.tg *,.mudando-tema .tg,.mudando-tema .tg *{transition:none!important}}
.rot-aj{display:flex;align-items:center;gap:8px}
.info{position:relative;z-index:11;display:inline-flex}
.info-b{all:unset;display:inline-flex;cursor:help;color:var(--mut);border-radius:50%;transition:transform .15s,color .15s}
.info-b:hover,.info-b:focus-visible,.info.aberto .info-b{transform:scale(1.2);color:var(--txt)}
.info-b:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
#erro{display:none;padding:32px;border-bottom:1px solid var(--linha);gap:32px;align-items:center;flex-wrap:wrap}
#erro.on{display:flex}
#erro svg{width:280px;height:200px;max-width:100%;flex:0 0 auto}
#erro .txt{flex:1 1 280px;min-width:0}
#erro h2{margin:0 0 8px;font-size:22px;color:var(--err)}
#erro p{margin:0 0 14px;line-height:1.55}
#erro .com{font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin-bottom:6px}
#erro ul{margin:0 0 16px;padding-left:20px;line-height:1.6}
#erro li{margin-bottom:4px}
#erro code{font:600 14px ui-monospace,Consolas,monospace;background:color-mix(in srgb,var(--mut) 18%,transparent);padding:1px 6px;border-radius:4px}
#erro details{margin-bottom:16px;font-size:14px;color:var(--mut)}
#erro summary{cursor:pointer}
#erro details pre{white-space:pre-wrap;word-break:break-word;margin:8px 0 0;font:13px ui-monospace,Consolas,monospace}
#erro .acoes{flex-wrap:wrap}
</style>
<div class="app">
<aside>
 <div class="bloco topo">
  <div class="marca"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--acc)" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M8 8v8M12 4v16M16 8v8M4 12h0M20 12h0"/></svg>Transcritor</div>
  <button class="tg" id="tema" type="button" role="switch" aria-checked="false" aria-label="Modo escuro"><svg class="tg-lua" viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/></svg><svg class="tg-sol" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg><span class="tg-b"></span></button>
 </div>
 <div class="bloco">
  <div class="rot">Arquivo</div>
  <div id="drop" tabindex="0" role="button">Solte o arquivo aqui<small>ou clique para escolher</small></div>
  <div id="nome"></div>
 </div>
 <div class="bloco">
  <div class="rot rot-aj">Ajustes
   <span class="info"><button type="button" class="info-b" aria-label="Informações sobre os ajustes" aria-describedby="nota-aj"><svg viewBox="0 0 48 48" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="M 24 4 C 12.972066 4 4 12.972074 4 24 C 4 35.027926 12.972066 44 24 44 C 35.027934 44 44 35.027926 44 24 C 44 12.972074 35.027934 4 24 4 z M 24 7 C 33.406615 7 41 14.593391 41 24 C 41 33.406609 33.406615 41 24 41 C 14.593385 41 7 33.406609 7 24 C 7 14.593391 14.593385 7 24 7 z M 24 14 A 2 2 0 0 0 24 18 A 2 2 0 0 0 24 14 z M 23.976562 20.978516 A 1.50015 1.50015 0 0 0 22.5 22.5 L 22.5 33.5 A 1.50015 1.50015 0 1 0 25.5 33.5 L 25.5 22.5 A 1.50015 1.50015 0 0 0 23.976562 20.978516 z"/></svg></button>
    <div class="nota" id="nota-aj" role="note">
     <div class="nota-c">Sobre os ajustes</div>
     <div class="nota-corpo">
      <section class="bl"><h4>Modelo</h4>
       <p>Define o equilíbrio entre precisão e velocidade: maior = mais preciso e mais lento. Cada modelo é baixado na primeira vez em que é usado.</p>
       <ul class="mods">
        <li><code>tiny</code><span>O mais rápido e o menos preciso. Só para testes.</span></li>
        <li><code>base</code><span>Muito rápido, precisão baixa. Áudio limpo e curto.</span></li>
        <li><code>small</code><span>Razoável em computadores modestos, com áudio limpo.</span></li>
        <li><code>medium</code><span>Boa precisão, porém lento. O turbo costuma ser melhor.</span></li>
        <li class="rec"><code>large-v3-turbo</code><span>Melhor equilíbrio. Recomendado para a maioria dos áudios.</span></li>
        <li><code>large-v3</code><span>Máxima precisão e mais lento. Para ruído, sotaques fortes e termos técnicos.</span></li>
       </ul></section>
      <section class="bl"><h4>Idioma</h4>
       <p>A detecção automática funciona bem na maioria dos casos. Escolher o idioma evita erros em áudios curtos ou com sotaque.</p></section>
     </div>
    </div></span>
  </div>
  <div class="campo"><label for="modelo">Escolha o modelo:</label>
   <select id="modelo">{% for m in modelos %}<option {{'selected' if m==padrao}}>{{m}}</option>{% endfor %}</select>
  </div>
  <div class="campo"><label for="idioma">Idioma</label>
   <select id="idioma"><option value="">Detectar automaticamente</option>
   <option value="pt">Português</option><option value="en">Inglês</option><option value="es">Espanhol</option></select></div>
 </div>
 <div class="rodape"><button id="go" disabled>Transcrever</button><p>Processado localmente</p></div>
</aside>
<dialog id="priv" aria-labelledby="priv-h">
 <div class="priv-c"><h2 id="priv-h">Política de Privacidade</h2>
  <button type="button" class="priv-x" id="fechar-priv" aria-label="Fechar"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button></div>
 <div class="priv-t">
  <section><h3>Preâmbulo</h3>
   <p>A presente Política de Privacidade estabelece, em observância à Lei nº 13.709, de 14 de agosto de 2018 (Lei Geral de Proteção de Dados Pessoais – LGPD), a forma pela qual a solução “Transcritor de Áudio” (“Solução”) trata, ou deixa de tratar, dados pessoais, bem como delimita as responsabilidades do usuário (“Usuário”) quanto ao conteúdo submetido à transcrição.</p></section>
  <section><h3>1. Da natureza e do processamento local</h3>
   <p>1.1. A Solução é executada integralmente no equipamento do Usuário, por meio de servidor local acessível apenas pelo endereço de loopback (127.0.0.1).</p>
   <p>1.2. A conversão de áudio em texto é realizada por modelo de reconhecimento de fala instalado e executado no próprio equipamento, sem recurso a serviços de processamento em nuvem.</p></section>
  <section><h3>2. Da ausência de coleta e de armazenamento</h3>
   <p>2.1. A Solução não coleta, não registra, não armazena, não compartilha nem comercializa dados pessoais ou quaisquer outras informações do Usuário, não mantendo cadastro, conta de acesso, cookies de rastreamento, ferramentas de análise de uso ou de publicidade.</p>
   <p>2.2. Os arquivos submetidos são gravados em arquivo temporário no equipamento do Usuário exclusivamente pelo tempo necessário ao processamento, sendo excluídos automaticamente ao seu término, inclusive na hipótese de falha.</p>
   <p>2.3. O texto transcrito é apresentado em tela e não é conservado pela Solução, cabendo exclusivamente ao Usuário decidir se o copiará ou o salvará em arquivo.</p>
   <p>2.4. Mantém-se, apenas no navegador do Usuário, a preferência de tema visual (claro ou escuro), dado de natureza técnica, que permanece no dispositivo, não identifica o Usuário e não é transmitido a terceiros.</p></section>
  <section><h3>3. Da ausência de transmissão a redes externas</h3>
   <p>3.1. Nenhum áudio, vídeo, texto transcrito ou outro dado do Usuário é enviado a servidores externos, redes de terceiros ou serviços de internet.</p>
   <p>3.2. Ressalva de natureza técnica: na primeira utilização de cada modelo de reconhecimento de fala, os arquivos do respectivo modelo são obtidos por download em repositório público na internet. Tal operação consiste exclusivamente no recebimento de arquivos, sem envio de conteúdo do Usuário. Após o download, o modelo permanece armazenado em cache local do equipamento.</p>
   <p>3.3. Como em qualquer conexão à internet, o provedor do repositório referido no item anterior poderá ter acesso a informações técnicas inerentes à conexão, como o endereço IP, o que se submete às políticas do respectivo provedor, sobre as quais a Solução não exerce controle.</p></section>
  <section><h3>4. Dos princípios aplicáveis (art. 6º da LGPD)</h3>
   <p>As operações da Solução orientam-se pelos princípios da finalidade, da adequação, da necessidade, da transparência, da segurança, da prevenção e da responsabilização e prestação de contas, com especial destaque para a minimização: não havendo coleta nem armazenamento de dados pelos responsáveis pela Solução, não se realiza, por estes, qualquer operação de tratamento de dados pessoais do Usuário ou de terceiros.</p></section>
  <section><h3>5. Do papel e dos deveres do Usuário</h3>
   <p>5.1. Os arquivos submetidos e as transcrições deles resultantes podem conter dados pessoais, inclusive dados pessoais sensíveis (art. 5º, II, da LGPD), tais como voz, nomes, dados de saúde, de crença, de filiação ou outras informações de terceiros. Nessa hipótese, o Usuário, ao definir as finalidades e os meios do tratamento, assume a posição de controlador (art. 5º, VI), devendo observar, entre outros deveres:</p>
   <ul>
    <li>a existência de base legal adequada para o tratamento (arts. 7º e 11);</li>
    <li>a obtenção de consentimento ou autorização dos titulares, quando exigível, especialmente na transcrição de conversas, reuniões ou gravações de terceiros;</li>
    <li>o respeito à finalidade, à adequação e à necessidade do tratamento;</li>
    <li>o atendimento aos direitos dos titulares previstos no art. 18, perante os quais responde diretamente.</li>
   </ul>
   <p>5.2. Incumbe ao Usuário adotar medidas de segurança técnicas e administrativas aptas a proteger os dados (art. 46), incluindo o controle de acesso ao equipamento, a guarda segura dos arquivos de áudio e dos textos gerados e a não exposição do servidor local à rede, uma vez que a Solução não dispõe de mecanismo de autenticação.</p>
   <p>5.3. Inexistindo dados mantidos pela Solução, não há informações a serem confirmadas, acessadas, corrigidas, anonimizadas, portadas ou eliminadas junto aos responsáveis por ela.</p></section>
  <section><h3>6. Da responsabilidade pelo conteúdo transcrito</h3>
   <p>6.1. O material submetido e o texto dele resultante são de exclusiva responsabilidade do Usuário, a quem compete administrar, revisar, armazenar, divulgar e eliminar o próprio conteúdo, bem como verificar sua licitude, titularidade e a existência das autorizações necessárias.</p>
   <p>6.2. Os desenvolvedores e distribuidores da Solução não acessam, não monitoram, não moderam, não validam nem controlam o conteúdo processado e, por conseguinte, não se responsabilizam, na máxima extensão permitida pela legislação aplicável, por:</p>
   <ul>
    <li>licitude, veracidade, origem, titularidade ou direitos autorais e conexos do material;</li>
    <li>violação de privacidade, intimidade, imagem, sigilo profissional, comercial ou industrial, ou de qualquer dever de confidencialidade;</li>
    <li>uso, divulgação ou destinação dada às transcrições;</li>
    <li>danos suportados pelo Usuário ou por terceiros em decorrência do conteúdo.</li>
   </ul>
   <p>6.3. A transcrição automática pode conter erros, omissões e imprecisões. Não há garantia de exatidão, devendo o Usuário revisar o resultado antes de utilizá-lo para fins formais, jurídicos, médicos, probatórios ou decisórios.</p></section>
  <section><h3>7. Das alterações e das disposições finais</h3>
   <p>7.1. Esta Política poderá ser alterada para refletir modificações na Solução ou na legislação aplicável, sendo a versão vigente aquela disponibilizada nesta página.</p>
   <p>7.2. Esta Política é regida pela legislação da República Federativa do Brasil. A utilização da Solução implica a ciência e a concordância do Usuário quanto aos termos aqui expostos.</p>
   <p class="data">Última atualização: 9 de dezembro de 2026.</p></section>
 </div>
</dialog>
<div id="velo"></div>
<div id="aviso" role="status" aria-live="polite"><i></i><span></span></div>
<input type="file" id="arq" accept="audio/*,video/*" hidden>
<main>
 <div class="barra">
  <div id="status" role="status" aria-live="polite">Aguardando arquivo</div>
  <div class="acoes"><button class="btn" id="copiar" type="button" disabled>Copiar</button><button class="btn" id="baixar" type="button" disabled>Baixar .txt</button></div>
 </div>
 <section id="erro" role="alert" aria-labelledby="erro-t">
  <div id="erro-arte"></div>
  <div class="txt">
   <h2 id="erro-t"></h2><p id="erro-m"></p>
   <div class="com">Como resolver</div><ul id="erro-d"></ul>
   <details id="erro-tec" hidden><summary>Detalhe técnico (para quem for pedir ajuda)</summary><pre id="erro-pre"></pre></details>
   <div class="acoes"><button class="btn" id="erro-tentar" type="button">Tentar de novo</button><button class="btn" id="erro-fechar" type="button">Fechar aviso</button></div>
  </div>
 </section>
 <div class="area" id="area">
 <div class="sec"><div class="rot">Transcrição</div>
  <textarea id="texto" readonly placeholder="A transcrição aparecerá aqui"></textarea></div>
 <div class="sec" style="border-bottom:0"><div class="rot">Segmentos</div>
  <div id="seg"><span class="vazio">Os trechos com horário aparecerão aqui.</span></div></div>
 <div class="carga" aria-hidden="true"><div class="carga-i"><div class="loader"></div><span>Transcrevendo</span></div></div>
 </div>
</main>
</div>
<footer class="rodape-pg"><button type="button" class="link" id="abrir-priv">Política de Privacidade</button></footer>
<script>
const $=i=>document.getElementById(i);let file=null;
const raiz=document.documentElement;
const rotuloTema=()=>{$('tema').setAttribute('aria-checked',String(raiz.dataset.tema==='escuro'))};
let tt;$('tema').onclick=()=>{raiz.classList.add('mudando-tema');clearTimeout(tt);tt=setTimeout(()=>raiz.classList.remove('mudando-tema'),500);const t=raiz.dataset.tema==='claro'?'escuro':'claro';raiz.dataset.tema=t;localStorage.setItem('tema',t);rotuloTema()};
rotuloTema();
const info=document.querySelector('.info'),nota=$('nota-aj');let tf;
const abrir=()=>{clearTimeout(tf);const l0=document.querySelector('aside').getBoundingClientRect().right+20;
 let l=l0,w=Math.min(520,innerWidth-l0-20);if(w<300){l=16;w=innerWidth-32}
 nota.style.left=l+'px';nota.style.width=w+'px';info.classList.add('aberto');document.body.classList.add('esc')};
const fechar=d=>{clearTimeout(tf);tf=setTimeout(()=>{info.classList.remove('aberto');document.body.classList.remove('esc')},d)};
info.addEventListener('mouseenter',abrir);info.addEventListener('mouseleave',()=>fechar(350));
info.addEventListener('focusin',abrir);info.addEventListener('focusout',()=>fechar(150));
addEventListener('keydown',e=>{if(e.key==='Escape')fechar(0)});
const priv=$('priv');let tp;
const abrirPriv=()=>{clearTimeout(tp);if(!priv.open)priv.showModal();requestAnimationFrame(()=>priv.classList.add('on'))};
const fecharPriv=()=>{priv.classList.remove('on');clearTimeout(tp);tp=setTimeout(()=>priv.open&&priv.close(),230)};
$('abrir-priv').onclick=abrirPriv;$('fechar-priv').onclick=fecharPriv;
priv.addEventListener('cancel',e=>{e.preventDefault();fecharPriv()});
priv.addEventListener('click',e=>{if(e.target===priv)fecharPriv()});
const SETA='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
const CHECK='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>';
document.querySelectorAll('select').forEach(sel=>{
 const lab=document.querySelector('label[for="'+sel.id+'"]');
 if(lab&&!lab.id)lab.id='lbl-'+sel.id;
 const w=document.createElement('div');w.className='cs';
 const b=document.createElement('button');b.type='button';b.className='cs-b';
 b.setAttribute('role','combobox');b.setAttribute('aria-haspopup','listbox');b.setAttribute('aria-expanded','false');
 if(lab)b.setAttribute('aria-labelledby',lab.id);
 const t=document.createElement('span');b.append(t);b.insertAdjacentHTML('beforeend',SETA);
 const ul=document.createElement('ul');ul.className='cs-l';ul.setAttribute('role','listbox');
 const ops=[...sel.options].map((o,i)=>{const li=document.createElement('li');li.setAttribute('role','option');li.id=sel.id+'-o'+i;
  const sp=document.createElement('span');sp.textContent=o.text;li.append(sp);li.insertAdjacentHTML('beforeend',CHECK);ul.append(li);return li});
 let at=0,aberto=false;
 const marcar=i=>{at=Math.max(0,Math.min(ops.length-1,i));ops.forEach((o,k)=>o.classList.toggle('ativo',k===at));b.setAttribute('aria-activedescendant',ops[at].id);ops[at].scrollIntoView({block:'nearest'})};
 const sinc=()=>{const i=sel.selectedIndex;t.textContent=sel.options[i].text;ops.forEach((o,k)=>o.setAttribute('aria-selected',k===i))};
 const abrirL=()=>{if(aberto)return;aberto=true;w.classList.remove('acima');w.classList.add('aberto');b.setAttribute('aria-expanded','true');
  const r=b.getBoundingClientRect();if(ul.offsetHeight>innerHeight-r.bottom-16&&r.top>innerHeight-r.bottom)w.classList.add('acima');marcar(sel.selectedIndex)};
 const fecharL=()=>{aberto=false;w.classList.remove('aberto');b.setAttribute('aria-expanded','false')};
 const escolher=i=>{sel.selectedIndex=i;sel.dispatchEvent(new Event('change',{bubbles:true}));sinc();fecharL();b.focus()};
 b.onclick=()=>aberto?fecharL():abrirL();
 b.onkeydown=e=>{const k=e.key;
  if(!aberto){if(k==='ArrowDown'||k==='ArrowUp'||k==='Enter'||k===' '){e.preventDefault();abrirL()}return}
  if(k==='ArrowDown'){e.preventDefault();marcar(at+1)}
  else if(k==='ArrowUp'){e.preventDefault();marcar(at-1)}
  else if(k==='Home'){e.preventDefault();marcar(0)}
  else if(k==='End'){e.preventDefault();marcar(ops.length-1)}
  else if(k==='Enter'||k===' '){e.preventDefault();escolher(at)}
  else if(k==='Escape'){e.preventDefault();fecharL()}
  else if(k==='Tab')fecharL()};
 ul.onmousedown=e=>e.preventDefault();
 ul.onclick=e=>{const li=e.target.closest('li');if(li)escolher(ops.indexOf(li))};
 ul.onmousemove=e=>{const li=e.target.closest('li');if(li&&ops.indexOf(li)!==at)marcar(ops.indexOf(li))};
 document.addEventListener('mousedown',e=>{if(aberto&&!w.contains(e.target))fecharL()});
 b.addEventListener('blur',()=>setTimeout(()=>{if(aberto&&!w.contains(document.activeElement))fecharL()},0));
 if(lab)lab.onclick=e=>{e.preventDefault();b.focus()};
 sel.after(w);w.append(b,ul);sel.classList.add('oculto');sinc();
});
const set=f=>{file=f;$('nome').textContent=f.name;$('go').disabled=false;$('status').textContent='Pronto para transcrever'};
$('drop').onclick=()=>$('arq').click();
$('drop').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();$('arq').click()}};
$('arq').onchange=e=>e.target.files[0]&&set(e.target.files[0]);
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('over')};
$('drop').ondragleave=()=>$('drop').classList.remove('over');
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('over');e.dataTransfer.files[0]&&set(e.dataTransfer.files[0])};
const ERROS={{ erros|tojson }};
const mostrarErro=(tipo,tec)=>{const e=ERROS[tipo]||ERROS.falha;
 $('erro-arte').innerHTML=e.arte;$('erro-t').textContent=e.titulo;$('erro-m').textContent=e.msg;
 $('erro-d').innerHTML=e.dicas.map(d=>'<li>'+d+'</li>').join('');
 $('erro-pre').textContent=tec||'';$('erro-tec').hidden=!tec;
 $('erro-tentar').style.display=tipo==='nao_encontrado'?'none':'';
 $('erro-fechar').textContent=tipo==='nao_encontrado'?'Voltar ao início':'Fechar aviso';
 $('erro').classList.add('on');$('status').textContent=e.titulo;$('erro').scrollIntoView({block:'nearest'})};
const fecharErro=()=>$('erro').classList.remove('on');
$('erro-fechar').onclick=()=>{if(ERROS_INICIAL==='nao_encontrado')location.href='/';else fecharErro()};
$('erro-tentar').onclick=()=>{fecharErro();file?$('go').click():mostrarErro('sem_arquivo')};
const ERROS_INICIAL={{ erro_inicial|tojson }};
if(ERROS_INICIAL)mostrarErro(ERROS_INICIAL);
$('go').onclick=async()=>{
 fecharErro();
 const fd=new FormData();fd.append('audio',file);fd.append('modelo',$('modelo').value);fd.append('idioma',$('idioma').value);
$('go').disabled=true;$('area').classList.add('carregando');$('status').textContent='Transcrevendo… (na primeira vez o modelo é baixado)';
 try{const r=await fetch('/transcrever',{method:'POST',body:fd});
  const j=await r.json().catch(()=>({tipo:'falha',erro:'HTTP '+r.status}));
  if(!r.ok){mostrarErro(j.tipo||'falha',j.erro);$('area').classList.remove('carregando');$('go').disabled=false;return}
  $('texto').value=j.texto;const ok=j.texto.trim()!=='';$('copiar').disabled=$('baixar').disabled=!ok;$('status').textContent=`${j.idioma} · ${j.duracao.toFixed(1)}s · ${$('modelo').value}`;
  $('seg').innerHTML='';j.segmentos.forEach(s=>{const d=document.createElement('div');
   const b=document.createElement('b');b.textContent=s.inicio;const t=document.createElement('span');t.textContent=s.texto;d.append(b,t);$('seg').append(d)});
 }catch(e){mostrarErro('sem_conexao',String(e))}
 $('area').classList.remove('carregando');$('go').disabled=false};
let ta;const aviso=(m,erro)=>{const e=$('aviso');e.querySelector('span').textContent=m;e.classList.toggle('erro',!!erro);e.classList.add('on');clearTimeout(ta);ta=setTimeout(()=>e.classList.remove('on'),2400)};
$('copiar').onclick=async()=>{const t=$('texto').value;if(!t.trim())return;
 try{await navigator.clipboard.writeText(t);aviso('Transcrição copiada')}
 catch(e){try{$('texto').select();if(!document.execCommand('copy'))throw e;getSelection().removeAllRanges();aviso('Transcrição copiada')}catch(_){aviso('Não foi possível copiar',true)}}};
$('baixar').onclick=()=>{if(!$('texto').value.trim())return;const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([$('texto').value],{type:'text/plain'}));
 a.download=(file?file.name.replace(/\\.[^.]+$/,''):'transcricao')+'.txt';a.click();aviso('Download iniciado')};
</script>
{% if dev %}<script>
(async()=>{let v=null;setInterval(async()=>{try{const j=await (await fetch('/__versao',{cache:'no-store'})).json();
 if(v===null)v=j.v;else if(j.v!==v)location.reload()}catch(e){}},1000)})();
</script>{% endif %}</html>"""

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Transcreve áudio para texto.")
    p.add_argument("arquivo", nargs="?", help="Arquivo de áudio (omita para abrir a interface web)")
    p.add_argument("--dev", action="store_true", help="modo desenvolvimento: recarrega ao salvar o app.py")
    p.add_argument("--modelo", default=MODELO_PADRAO, choices=MODELOS)
    p.add_argument("--idioma", default=None, help="ex.: pt, en (padrão: detectar)")
    a = p.parse_args()
    main_cli(a) if a.arquivo else main_web(a.dev)
