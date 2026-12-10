# Transcritor de Áudio

Aplicação que transcreve áudio (ou vídeo) para texto, rodando 100% local com [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Nenhum arquivo é enviado para a internet.

Funciona de duas formas: interface web e linha de comando.

## Requisitos

- Python 3.10 ou superior
- [FFmpeg](https://ffmpeg.org/) instalado e disponível no PATH

## Instalação

```powershell
pip install -r requirements.txt
```

## Uso

### Interface web

```powershell
python app.py
```

Abra http://127.0.0.1:5000, arraste um arquivo, escolha o modelo e o idioma e clique em **Transcrever**. Você pode copiar o texto, baixar um `.txt` e ver os trechos com horário.

### Linha de comando

```powershell
python app.py meu_audio.mp3 --modelo large-v3-turbo --idioma pt
```

O texto é exibido no terminal e salvo em um `.txt` ao lado do arquivo original.

| Opção | Descrição | Padrão |
|---|---|---|
| `--modelo` | `tiny`, `base`, `small`, `medium`, `large-v3-turbo` ou `large-v3` | `large-v3-turbo` |
| `--idioma` | Código do idioma (`pt`, `en`, `es`...). Omita para detectar automaticamente | detecção automática |

## Modelos

Quanto maior o modelo, mais preciso e mais lento. Cada modelo é baixado automaticamente na primeira vez em que é usado (o padrão `large-v3-turbo` tem cerca de 1,6 GB: quase tão preciso quanto o `large-v3` e bem mais rápido). O `large-v3` (~3 GB) é o mais preciso, porém lento em CPU; use-o para áudios difíceis.

## GPU (opcional)

Por padrão usa a CPU. Com placa NVIDIA e CUDA instalados:

```powershell
$env:WHISPER_DEVICE = "cuda"
python app.py
```

## Formatos suportados

MP3, WAV, M4A, OGG, MP4 e a maioria dos formatos que o FFmpeg lê.

## Observações

- A versão do `av` está limitada a `<17` em `requirements.txt` porque versões mais novas quebram o `faster-whisper`.
- O servidor web escuta apenas em `127.0.0.1` e não tem autenticação; não o exponha na rede.
