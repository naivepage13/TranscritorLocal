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
.app{display:flex;flex-wrap:wrap;min-height:100vh}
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
  <button class="btn" id="tema" type="button" aria-label="Alternar entre modo claro e escuro" style="padding:0 12px"></button>
 </div>
 <div class="bloco">
  <div class="rot">Arquivo</div>
  <div id="drop" tabindex="0" role="button">Solte o arquivo aqui<small>ou clique para escolher</small></div>
  <div id="nome"></div>
 </div>
 <div class="bloco">
  <div class="rot">Ajustes</div>
  <div class="campo"><label for="modelo">Modelo (maior = mais preciso, mais lento)</label>
   <select id="modelo">{% for m in modelos %}<option {{'selected' if m==padrao}}>{{m}}</option>{% endfor %}</select>
  </div>
  <div class="campo"><label for="idioma">Idioma</label>
   <select id="idioma"><option value="">Detectar automaticamente</option>
   <option value="pt">Português</option><option value="en">Inglês</option><option value="es">Espanhol</option></select></div>
 </div>
 <div class="rodape"><button id="go" disabled>Transcrever</button><p>Processado localmente</p></div>
</aside>
<input type="file" id="arq" accept="audio/*,video/*" hidden>
<main>
 <div class="barra">
  <div id="status" role="status" aria-live="polite">Aguardando arquivo</div>
  <div class="acoes"><button class="btn" id="copiar" type="button">Copiar</button><button class="btn" id="baixar" type="button">Baixar .txt</button></div>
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
 <div class="sec"><div class="rot">Transcrição</div>
  <textarea id="texto" readonly placeholder="A transcrição aparecerá aqui"></textarea></div>
 <div class="sec" style="border-bottom:0"><div class="rot">Segmentos</div>
  <div id="seg"><span class="vazio">Os trechos com horário aparecerão aqui.</span></div></div>
</main>
</div>
<script>
const $=i=>document.getElementById(i);let file=null;
const raiz=document.documentElement;
const rotuloTema=()=>{$('tema').textContent=raiz.dataset.tema==='claro'?'Modo escuro':'Modo claro'};
$('tema').onclick=()=>{const t=raiz.dataset.tema==='claro'?'escuro':'claro';raiz.dataset.tema=t;localStorage.setItem('tema',t);rotuloTema()};
rotuloTema();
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
 $('go').disabled=true;$('status').textContent='Transcrevendo… (na primeira vez o modelo é baixado)';
 try{const r=await fetch('/transcrever',{method:'POST',body:fd});
  const j=await r.json().catch(()=>({tipo:'falha',erro:'HTTP '+r.status}));
  if(!r.ok){mostrarErro(j.tipo||'falha',j.erro);$('go').disabled=false;return}
  $('texto').value=j.texto;$('status').textContent=`${j.idioma} · ${j.duracao.toFixed(1)}s · ${$('modelo').value}`;
  $('seg').innerHTML='';j.segmentos.forEach(s=>{const d=document.createElement('div');
   const b=document.createElement('b');b.textContent=s.inicio;const t=document.createElement('span');t.textContent=s.texto;d.append(b,t);$('seg').append(d)});
 }catch(e){mostrarErro('sem_conexao',String(e))}
 $('go').disabled=false};
$('copiar').onclick=()=>navigator.clipboard.writeText($('texto').value);
$('baixar').onclick=()=>{const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([$('texto').value],{type:'text/plain'}));
 a.download=(file?file.name.replace(/\\.[^.]+$/,''):'transcricao')+'.txt';a.click()};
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
