"""Catálogo de erros da interface: título, mensagem, dicas e ilustração (SVG) de cada tipo.

As ilustrações têm volume (gradientes, brilhos e sombras) e usam objetos do universo do
áudio. Os objetos têm cores neutras fixas; só o brilho de fundo (--acc) e os pontos de
falha (--err) acompanham o tema claro/escuro.
"""


def _mix(cor, pct, com):
    return f"color-mix(in srgb,{cor} {100 - pct}%,{com})"


def _lg(i, stops, x2=0, y2=1):
    s = "".join(f'<stop offset="{o}" style="stop-color:{c}"/>' for o, c in stops)
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def _defs(p):
    A, E = "var(--acc)", "var(--err)"
    return (
        "<defs>"
        f'<radialGradient id="{p}g"><stop offset="0" style="stop-color:{A};stop-opacity:.30"/><stop offset="1" style="stop-color:{A};stop-opacity:0"/></radialGradient>'
        f'<radialGradient id="{p}eg"><stop offset="0" style="stop-color:{E};stop-opacity:.55"/><stop offset="1" style="stop-color:{E};stop-opacity:0"/></radialGradient>'
        f'<filter id="{p}b" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="4"/></filter>'
        + _lg(f"{p}m", [(0, "#f1f4f7"), (.3, "#aeb6bf"), (.7, "#636b75"), (1, "#9aa2ab")], 1, 0)  # aço (cilindro)
        + _lg(f"{p}ms", [(0, "#f6f8fa"), (1, "#8d959f")])  # aço (vertical)
        + _lg(f"{p}d", [(0, "#555b64"), (.5, "#2a2d33"), (1, "#16181b")], 1, 0)  # plástico escuro (horizontal)
        + _lg(f"{p}dv", [(0, "#4a4f57"), (1, "#16181b")])  # plástico escuro (vertical)
        + _lg(f"{p}a", [(0, _mix(A, 45, "#fff")), (.5, A), (1, _mix(A, 45, "#000"))])
        + _lg(f"{p}r", [(0, _mix(E, 40, "#fff")), (.5, E), (1, _mix(E, 40, "#000"))])
        + "</defs>"
    )


def _cena(p, corpo, erro_glow=(140, 100)):
    """Fundo comum: brilho do tema, brilho de erro e sombra no chão."""
    ex, ey = erro_glow
    return (
        '<svg viewBox="0 0 280 200" role="img" aria-hidden="true">'
        + _defs(p)
        + f'<ellipse cx="140" cy="100" rx="136" ry="96" fill="url(#{p}g)"/>'
        + f'<circle cx="{ex}" cy="{ey}" r="46" fill="url(#{p}eg)"/>'
        + f'<ellipse cx="140" cy="176" rx="82" ry="9" fill="#000" opacity=".42" filter="url(#{p}b)"/>'
        + corpo
        + "</svg>"
    )


def _raio(p, x, y, s=1.0, rot=0):
    """Raio/faísca de erro com volume."""
    return (
        f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
        f'<path d="M6 -28 L-12 4 H-1 L-8 30 L14 -6 H3 Z" fill="url(#{p}r)" stroke="#fff" stroke-opacity=".55" stroke-width="1" stroke-linejoin="round"/></g>'
    )


def _brilho(x, y, r=4, cor="#fff", op=.9):
    return (
        f'<path d="M{x} {y - r * 2}Q{x} {y} {x + r * 2} {y}Q{x} {y} {x} {y + r * 2}Q{x} {y} {x - r * 2} {y}Q{x} {y} {x} {y - r * 2}Z" '
        f'fill="{cor}" opacity="{op}"/>'
    )


def _cabo(d, larg=9):
    return (
        f'<path d="{d}" fill="none" stroke="#14161a" stroke-width="{larg}" stroke-linecap="round"/>'
        f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="{larg * .28}" stroke-linecap="round" transform="translate(-1.2 -1.6)"/>'
    )


def _sem_conexao():
    p = "sc"
    c = (
        _cabo("M-6 168C34 168 40 118 78 108")
        # plugue
        + f'<rect x="70" y="78" width="54" height="60" rx="14" fill="url(#{p}d)"/>'
        + '<rect x="73" y="81" width="48" height="10" rx="5" fill="#fff" opacity=".13"/>'
        + f'<rect x="112" y="84" width="14" height="48" rx="5" fill="url(#{p}a)"/>'
        + f'<rect x="124" y="88" width="30" height="9" rx="3" fill="url(#{p}ms)"/>'
        + f'<rect x="124" y="119" width="30" height="9" rx="3" fill="url(#{p}ms)"/>'
        + '<rect x="124" y="89.5" width="30" height="2" fill="#fff" opacity=".7"/>'
        + '<circle cx="90" cy="108" r="4" fill="var(--acc)"/><circle cx="90" cy="108" r="9" fill="var(--acc)" opacity=".18"/>'
        # tomada
        + _cabo("M232 100C258 96 262 60 276 40")
        + f'<rect x="178" y="68" width="62" height="80" rx="14" fill="url(#{p}d)"/>'
        + '<rect x="181" y="71" width="56" height="10" rx="5" fill="#fff" opacity=".13"/>'
        + f'<rect x="178" y="68" width="14" height="80" rx="6" fill="#0c0d0f" opacity=".55"/>'
        + '<rect x="180" y="89" width="22" height="11" rx="3" fill="#050506"/><rect x="180" y="116" width="22" height="11" rx="3" fill="#050506"/>'
        + '<rect x="181" y="90" width="20" height="2" fill="#fff" opacity=".18"/>'
        # faíscas no vão
        + _raio(p, 161, 108, 1.1, 8)
        + _brilho(150, 80, 4, "var(--err)")
        + _brilho(172, 138, 3, "var(--err)", .8)
        + '<circle cx="146" cy="136" r="2.2" fill="var(--err)"/><circle cx="176" cy="84" r="2" fill="var(--err)"/>'
    )
    return _cena(p, c, (161, 108))


def _sem_arquivo():
    p = "sa"
    c = (
        # aba e fundo da pasta
        f'<path d="M64 74a8 8 0 0 1 8-8h34l9 10h88a8 8 0 0 1 8 8v66H64z" fill="url(#{p}dv)"/>'
        + '<path d="M66 76 h38 l9 10 h92" stroke="#fff" stroke-opacity=".18" stroke-width="1.5" fill="none"/>'
        # interior escuro
        + '<path d="M70 92h140v50H70z" fill="#0a0b0d" opacity=".75"/>'
        # documento-fantasma flutuando
        + '<g opacity=".95"><rect x="108" y="30" width="64" height="76" rx="8" fill="var(--acc)" opacity=".10" stroke="var(--acc)" stroke-width="2.2" stroke-dasharray="5 6"/>'
        + "".join(f'<rect x="{126 + i * 9}" y="{64 - h / 2}" width="4.5" height="{h}" rx="2.2" fill="var(--acc)" opacity=".55"/>' for i, h in enumerate([8, 18, 28, 14, 6]))
        + "</g>"
        # frente da pasta
        + f'<path d="M58 104a8 8 0 0 1 8-8h148a8 8 0 0 1 8 8l-6 52a8 8 0 0 1-8 7H72a8 8 0 0 1-8-7z" fill="url(#{p}ms)"/>'
        + '<path d="M62 106a6 6 0 0 1 6-6h144a6 6 0 0 1 6 6" stroke="#fff" stroke-width="2" fill="none" opacity=".85"/>'
        + f'<rect x="116" y="124" width="48" height="8" rx="4" fill="url(#{p}a)"/>'
        # balão de interrogação
        + f'<circle cx="206" cy="46" r="20" fill="url(#{p}r)"/><ellipse cx="200" cy="38" rx="11" ry="6" fill="#fff" opacity=".28"/>'
        + '<text x="206" y="55" text-anchor="middle" font-size="28" font-weight="800" fill="#fff" font-family="system-ui,sans-serif">?</text>'
        + _brilho(80, 46, 4, "var(--acc)", .85)
    )
    return _cena(p, c, (206, 46))


def _grande_demais():
    p = "gd"
    alturas = [26, 42, 60, 76, 88, 78, 62, 46, 30]
    barras = ""
    for i, h in enumerate(alturas):
        x = 92 + i * 11.6
        topo = 106 - h
        barras += f'<rect x="{x}" y="{topo}" width="9" height="{h + 8}" rx="4.5" fill="url(#{p}a)"/>'
        barras += f'<rect x="{x + 1.6}" y="{topo + 3}" width="2.2" height="{h * .55}" rx="1.1" fill="#fff" opacity=".6"/>'
    # barras soltas voando para fora
    voando = (
        f'<rect x="60" y="34" width="8" height="30" rx="4" fill="url(#{p}a)" transform="rotate(-24 64 49)"/>'
        f'<rect x="214" y="48" width="8" height="26" rx="4" fill="url(#{p}a)" transform="rotate(22 218 61)"/>'
        f'<rect x="196" y="20" width="6" height="18" rx="3" fill="url(#{p}a)" opacity=".75" transform="rotate(34 199 29)"/>'
        f'<rect x="78" y="14" width="6" height="16" rx="3" fill="url(#{p}a)" opacity=".7" transform="rotate(-30 81 22)"/>'
    )
    c = (
        # aba traseira (aberta para cima)
        f'<path d="M88 104 L192 104 L184 74 L96 74Z" fill="url(#{p}ms)" opacity=".92"/>'
        + '<path d="M96 74 L184 74" stroke="#fff" stroke-width="2" opacity=".8"/>'
        # interior escuro da caixa
        + '<path d="M86 104 L194 104 L204 118 L76 118Z" fill="#050506"/>'
        # abas laterais dobradas para fora (atrás das ondas, em perspectiva)
        + f'<path d="M76 118 L86 104 L48 94 L36 112Z" fill="url(#{p}ms)"/><path d="M48 94 L86 104" stroke="#fff" stroke-width="1.6" opacity=".8"/>'
        + f'<path d="M204 118 L194 104 L232 94 L244 112Z" fill="url(#{p}ms)"/><path d="M232 94 L194 104" stroke="#fff" stroke-width="1.6" opacity=".8"/>'
        # brilho das ondas saindo da caixa
        + '<ellipse cx="140" cy="68" rx="62" ry="50" fill="var(--acc)" opacity=".16"/>'
        + barras
        # frente da caixa (abaulada pelo peso)
        + f'<linearGradient id="{p}f" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a919b"/><stop offset=".5" stop-color="#5b626c"/><stop offset="1" stop-color="#3a3f47"/></linearGradient>'
        + f'<path d="M76 118 H204 Q210 142 204 170 a6 6 0 0 1-6 5 H82 a6 6 0 0 1-6-5 Q70 142 76 118Z" fill="url(#{p}f)"/>'
        + '<path d="M76 118 H204" stroke="#fff" stroke-opacity=".4" stroke-width="2.4" stroke-linecap="round"/>'
        + '<path d="M82 124 Q78 144 82 168" stroke="#fff" stroke-opacity=".16" stroke-width="2" fill="none" stroke-linecap="round"/>'
        # fita adesiva rompendo
        + f'<rect x="132" y="118" width="16" height="30" fill="url(#{p}a)" opacity=".85"/>'
        + '<path d="M132 148 l4 -4 l4 4 l4 -4 l4 4" fill="none" stroke="#050506" stroke-opacity=".55" stroke-width="1.4"/>'
        # marcas de tensão
        + '<path d="M90 130 L100 136 M88 144 L99 146 M190 130 L180 136 M192 144 L181 146" stroke="#fff" stroke-opacity=".28" stroke-width="1.6" stroke-linecap="round"/>'
        # etiqueta de peso
        + '<g transform="rotate(-3 116 150)"><rect x="92" y="136" width="52" height="28" rx="4" fill="#f4f6f8"/>'
        + '<rect x="92" y="136" width="52" height="7" rx="4" fill="url(#{p}r)"/>'.replace("{p}", p)
        + '<text x="118" y="157" text-anchor="middle" font-size="12.5" font-weight="800" fill="#16181b" font-family="system-ui,sans-serif">500 MB</text></g>'
        # setas "esticando"
        + voando
        # selo de alerta
        + f'<path d="M230 24 L248 56 H212Z" fill="url(#{p}r)" stroke="#fff" stroke-opacity=".7" stroke-width="1.5" stroke-linejoin="round"/>'
        + '<path d="M230 33v12" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/><circle cx="230" cy="51" r="2" fill="#fff"/>'
        + _brilho(44, 62, 4, "var(--acc)", .9) + _brilho(168, 18, 3, "var(--acc)", .8)
    )
    return _cena(p, c, (230, 42))


def _formato():
    p = "fm"
    grooves = "".join(f'<circle cx="124" cy="100" r="{r}" fill="none" stroke="#fff" stroke-opacity="{.05 + (i % 3) * .025}" stroke-width="1"/>' for i, r in enumerate(range(26, 66, 4)))
    c = (
        # capa de papelão atrás
        f'<rect x="140" y="38" width="100" height="124" rx="6" fill="url(#{p}ms)" transform="rotate(7 190 100)"/>'
        + '<rect x="150" y="50" width="80" height="6" rx="3" fill="#000" opacity=".25" transform="rotate(7 190 100)"/>'
        + '<rect x="150" y="62" width="48" height="5" rx="2.5" fill="#000" opacity=".18" transform="rotate(7 190 100)"/>'
        # disco
        + f'<radialGradient id="{p}v" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#3b3e45"/><stop offset="1" stop-color="#0b0c0e"/></radialGradient>'
        + f'<circle cx="124" cy="100" r="68" fill="url(#{p}v)"/>'
        + grooves
        + '<path d="M124 100 L172 52 A68 68 0 0 1 188 78Z" fill="#fff" opacity=".07"/>'
        + '<path d="M124 100 L76 148 A68 68 0 0 1 60 122Z" fill="#fff" opacity=".07"/>'
        + f'<circle cx="124" cy="100" r="24" fill="url(#{p}a)"/>'
        + '<circle cx="124" cy="100" r="24" fill="none" stroke="#fff" stroke-opacity=".4"/>'
        + '<text x="124" y="108.5" text-anchor="middle" font-size="24" font-weight="800" fill="#fff" font-family="system-ui,sans-serif" opacity=".92">?</text>'
        + '<circle cx="124" cy="100" r="3" fill="#0b0c0e"/>'
        # rachadura real no vinil: fenda escura com borda iluminada e ramificações
        + '<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
        + '<path d="M172 53 L163 68 L170 75 L158 90 L150 87 L142 98" stroke="#fff" stroke-opacity=".55" stroke-width="1.4" transform="translate(1.4 1.2)"/>'
        + '<path d="M172 53 L163 68 L170 75 L158 90 L150 87 L142 98" stroke="#020203" stroke-width="3.4"/>'
        + '<path d="M163 68 L152 66 L146 58" stroke="#020203" stroke-width="1.8"/>'
        + '<path d="M170 75 L181 80 L186 90" stroke="#020203" stroke-width="1.8"/>'
        + '<path d="M158 90 L152 100 L154 108" stroke="#020203" stroke-width="1.5"/>'
        + '<path d="M163 68 L152 66 L146 58 M170 75 L181 80 L186 90" stroke="#fff" stroke-opacity=".3" stroke-width=".8" transform="translate(1 1)"/>'
        + '</g>'
        # lasca na borda onde a trinca nasce
        + '<path d="M176 52 L184 62 L174 60 Z" fill="#14161a"/>'
        + '<path d="M170 50 Q178 52 186 64" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1"/>'
        # caco caído
        + '<g transform="translate(196 138) rotate(28)"><path d="M0 0 L38 -6 A40 40 0 0 1 24 24Z" fill="#1a1c20" stroke="#fff" stroke-opacity=".25"/>'
        + '<path d="M6 2 A26 26 0 0 0 20 16 M10 -1 A32 32 0 0 0 28 12" fill="none" stroke="#fff" stroke-opacity=".12"/></g>'
        + f'<circle cx="214" cy="60" r="15" fill="url(#{p}r)"/><path d="M208 54l12 12M220 54l-12 12" stroke="#fff" stroke-width="3.2" stroke-linecap="round"/>'
        + _brilho(60, 52, 4, "var(--acc)", .85)
    )
    return _cena(p, c, (160, 82))


def _falha():
    p = "fl"
    c = (
        # fumaça
        '<circle cx="132" cy="22" r="9" fill="#fff" opacity=".10"/><circle cx="146" cy="12" r="12" fill="#fff" opacity=".08"/><circle cx="160" cy="24" r="8" fill="#fff" opacity=".10"/>'
        # haste e base
        + f'<rect x="136" y="146" width="8" height="22" fill="url(#{p}m)"/>'
        + f'<ellipse cx="140" cy="170" rx="38" ry="7" fill="url(#{p}dv)"/><ellipse cx="140" cy="168" rx="38" ry="6" fill="none" stroke="#fff" stroke-opacity=".25"/>'
        # corpo e cápsula
        + f'<rect x="116" y="100" width="48" height="50" rx="10" fill="url(#{p}d)"/>'
        + f'<rect x="116" y="110" width="48" height="7" fill="url(#{p}a)"/>'
        + f'<pattern id="{p}t" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0h6M0 0v6" stroke="#2a2d33" stroke-width="1.4"/></pattern>'
        + f'<rect x="104" y="26" width="72" height="82" rx="36" fill="url(#{p}m)"/>'
        + f'<rect x="104" y="26" width="72" height="82" rx="36" fill="url(#{p}t)" opacity=".7"/>'
        + '<ellipse cx="124" cy="48" rx="8" ry="16" fill="#fff" opacity=".55" transform="rotate(12 124 48)"/>'
        + '<rect x="104" y="26" width="72" height="82" rx="36" fill="none" stroke="#fff" stroke-opacity=".35"/>'
        # rachadura real na grade/cápsula: fenda escura, borda iluminada e ramificações
        + '<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
        + '<path d="M148 27 L140 46 L151 55 L139 72 L147 80 L138 98" stroke="#fff" stroke-opacity=".6" stroke-width="1.5" transform="translate(1.6 1)"/>'
        + '<path d="M148 27 L140 46 L151 55 L139 72 L147 80 L138 98" stroke="#020203" stroke-width="3.6"/>'
        + '<path d="M140 46 L130 44 L124 36" stroke="#020203" stroke-width="2"/>'
        + '<path d="M151 55 L162 58 L167 68" stroke="#020203" stroke-width="2"/>'
        + '<path d="M139 72 L129 76 L127 86" stroke="#020203" stroke-width="1.6"/>'
        + '<path d="M147 80 L156 88 L155 96" stroke="#020203" stroke-width="1.6"/>'
        + '<path d="M140 46 L130 44 L124 36 M151 55 L162 58 L167 68" stroke="#fff" stroke-opacity=".35" stroke-width=".9" transform="translate(1 1)"/>'
        + '</g>'
        # trama da grade entortada ao redor da fenda
        + '<path d="M133 50 L141 58 M157 62 L149 70 M131 84 L141 90" stroke="#fff" stroke-opacity=".35" stroke-width="1.2" stroke-linecap="round"/>'
        + _raio(p, 70, 62, .85, -12) + _raio(p, 212, 70, .75, 14)
        + _brilho(222, 112, 3, "var(--err)", .85) + _brilho(58, 112, 3, "var(--acc)", .8)
    )
    return _cena(p, c, (146, 66))


def _modelo():
    p = "md"
    nuvem = (
        f'<linearGradient id="{p}n" gradientUnits="userSpaceOnUse" x1="0" y1="26" x2="0" y2="96"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#9aa5b1"/></linearGradient>'
        f'<g fill="url(#{p}n)"><circle cx="106" cy="68" r="24"/><circle cx="140" cy="54" r="30"/><circle cx="176" cy="68" r="24"/><rect x="106" y="66" width="70" height="28" rx="14"/></g>'
        + '<ellipse cx="128" cy="40" rx="16" ry="7" fill="#fff" opacity=".85" transform="rotate(-18 128 40)"/>'
    )
    c = (
        nuvem
        # selo de "sem conexão"
        + f'<circle cx="196" cy="86" r="15" fill="url(#{p}r)" stroke="#fff" stroke-opacity=".7" stroke-width="1.5"/><path d="M190 80l12 12M202 80l-12 12" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
        # seta de download quebrada
        + f'<rect x="133" y="96" width="14" height="22" rx="4" fill="url(#{p}a)"/>'
        + _raio(p, 140, 128, .55, 0)
        + f'<path d="M122 150l18 22 18-22h-10v-14h-16v14z" transform="translate(0 -12)" fill="url(#{p}a)" opacity=".38"/>'
        # bandeja com progresso
        + f'<rect x="78" y="156" width="124" height="20" rx="10" fill="url(#{p}dv)"/>'
        + '<rect x="82" y="160" width="116" height="12" rx="6" fill="#050506" opacity=".8"/>'
        + f'<rect x="82" y="160" width="38" height="12" rx="6" fill="url(#{p}a)"/>'
        + '<rect x="85" y="161.5" width="30" height="3" rx="1.5" fill="#fff" opacity=".6"/>'
        + _brilho(70, 40, 4, "var(--acc)", .85) + _brilho(222, 140, 3, "var(--acc)", .7)
    )
    return _cena(p, c, (196, 86))


def _carretel(p, cx, cy):
    """Carretel da fita cassete: fita enrolada, miolo de aço e dentes."""
    dentes = "".join(
        f'<rect x="{cx - 1.3}" y="{cy - 7.6}" width="2.6" height="4.4" rx="1" fill="#2a2d33" transform="rotate({a} {cx} {cy})"/>'
        for a in range(0, 360, 60)
    )
    return (
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="#2b1f19"/>'
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="none" stroke="#fff" stroke-opacity=".12"/>'
        f'<circle cx="{cx}" cy="{cy}" r="9.5" fill="url(#{p}m)"/>'
        f'<circle cx="{cx}" cy="{cy}" r="4.4" fill="#0b0c0e"/>'
        + dentes
    )


def _nao_encontrado():
    p = "nf"
    furos = "".join(f'<circle cx="{x}" cy="154" r="{r}" fill="#0b0c0e"/>' for x, r in [(104, 1.8), (120, 1.8), (140, 2.6), (160, 1.8), (176, 1.8)])
    parafusos = "".join(
        f'<circle cx="{x}" cy="{y}" r="3" fill="url(#{p}m)" stroke="#000" stroke-opacity=".35" stroke-width=".6"/><path d="M{x - 1.6} {y + 1.6}L{x + 1.6} {y - 1.6}" stroke="#2a2d33" stroke-width=".9"/>'
        for x, y in [(70, 82), (210, 82), (70, 152), (210, 152)]
    )
    c = (
        # corpo da fita cassete (levemente inclinado, apoiado no chão)
        '<g transform="translate(0 22) rotate(-5 140 96)">'
        + f'<rect x="56" y="48" width="168" height="108" rx="11" fill="url(#{p}ms)" stroke="#6f7782" stroke-width="1.6"/>'
        + '<rect x="59" y="51" width="162" height="8" rx="4" fill="#fff" opacity=".7"/>'
        + parafusos
        # etiqueta
        + '<rect x="74" y="60" width="132" height="42" rx="5" fill="#f6f7f9" stroke="#000" stroke-opacity=".12"/>'
        + f'<path d="M74 66a5 5 0 0 1 5-5h122a5 5 0 0 1 5 5v7H74z" fill="url(#{p}r)"/>'
        + '<text x="140" y="94.5" text-anchor="middle" font-size="27" font-weight="900" fill="#b8321f" font-family="system-ui,sans-serif" letter-spacing="2">404</text>'
        + '<path d="M84 79h30M166 79h30" stroke="#000" stroke-opacity=".18" stroke-width="1.6" stroke-linecap="round"/>'
        # janela com carretéis
        + '<rect x="88" y="106" width="104" height="32" rx="16" fill="#0b0c0e"/>'
        + _carretel(p, 112, 122) + _carretel(p, 168, 122)
        + '<path d="M96 110 Q140 104 184 110" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="2" stroke-linecap="round"/>'
        + '<rect x="88" y="106" width="104" height="32" rx="16" fill="none" stroke="#fff" stroke-opacity=".18"/>'
        # base com furos
        + f'<path d="M92 142 H188 L196 156 H84Z" fill="url(#{p}dv)"/>'
        + furos.replace('cy="154"', 'cy="150"')
        + "</g>"
        # fita solta pelo chão, saindo do carretel esquerdo
        + '<path d="M116 148 C102 170 64 160 62 176 C60 190 108 190 148 182 C192 174 222 188 248 166" fill="none" stroke="#120d0a" stroke-width="6" stroke-linecap="round"/>'
        + '<path d="M116 148 C102 170 64 160 62 176 C60 190 108 190 148 182 C192 174 222 188 248 166" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="1.6" stroke-linecap="round" transform="translate(-1 -1.6)"/>'
        # pequenos elementos de destaque
        + _brilho(44, 62, 4, "var(--acc)", .9) + _brilho(238, 52, 4, "var(--acc)", .85) + _brilho(214, 24, 3, "var(--err)", .75)
    )
    return _cena(p, c, (140, 100))


ARTES = {
    "sem_conexao": _sem_conexao(),
    "sem_arquivo": _sem_arquivo(),
    "grande_demais": _grande_demais(),
    "formato": _formato(),
    "falha": _falha(),
    "modelo": _modelo(),
    "nao_encontrado": _nao_encontrado(),
}

ERROS = {
    "sem_conexao": dict(
        titulo="O programa parou de responder",
        msg="A tela não conseguiu falar com o Transcritor que roda no seu computador. Provavelmente a janela preta (terminal) foi fechada.",
        dicas=[
            "Abra o terminal de novo e rode <code>python app.py</code>.",
            "Se a janela do terminal estiver aberta, procure por mensagens de erro nela.",
            "Depois, recarregue esta página (tecla F5) e tente de novo.",
        ],
    ),
    "sem_arquivo": dict(
        titulo="Falta escolher o arquivo",
        msg="Você ainda não indicou qual áudio ou vídeo quer transformar em texto.",
        dicas=[
            "Arraste o arquivo para a caixa pontilhada, ou clique nela para procurar no computador.",
            "Quando o nome do arquivo aparecer, o botão Transcrever será liberado.",
        ],
    ),
    "grande_demais": dict(
        titulo="O arquivo é grande demais",
        msg="O Transcritor aceita arquivos de até 500 MB (meio gigabyte). O seu passa desse tamanho.",
        dicas=[
            "Se for um vídeo, salve só o áudio dele (MP3 é bem menor).",
            "Corte a gravação em partes menores e transcreva uma por vez.",
            "Gravações muito longas e em alta qualidade costumam ser as que ficam grandes.",
        ],
    ),
    "formato": dict(
        titulo="Não consegui abrir esse arquivo",
        msg="O arquivo pode estar danificado, ser de um tipo que o programa não conhece ou não ter som nenhum.",
        dicas=[
            "Confira se o arquivo toca normalmente no seu computador.",
            "Prefira formatos comuns: MP3, WAV, M4A, OGG ou MP4.",
            "Se baixou da internet, tente baixar de novo; o download pode ter vindo incompleto.",
            "Sem o FFmpeg instalado alguns formatos não abrem. Veja o passo a passo no README.",
        ],
    ),
    "falha": dict(
        titulo="Algo deu errado na transcrição",
        msg="O programa começou a trabalhar, mas parou no meio do caminho. Isso pode acontecer quando o computador está sem memória.",
        dicas=[
            "Tente de novo: às vezes resolve na segunda tentativa.",
            "Escolha um modelo menor (como <b>small</b> ou <b>base</b>). É mais rápido e usa menos memória.",
            "Feche outros programas pesados e tente outra vez.",
        ],
    ),
    "modelo": dict(
        titulo="Não deu para preparar o modelo",
        msg="O modelo é o \"cérebro\" que entende a fala. Ele precisa ser baixado uma única vez, e isso não funcionou.",
        dicas=[
            "Conecte-se à internet e tente de novo. Depois do primeiro download, ele funciona offline.",
            "Os modelos grandes têm vários GB: confirme se há espaço livre no disco.",
            "Se a conexão estiver lenta, comece por um modelo menor (<b>small</b> ou <b>base</b>).",
        ],
    ),
    "nao_encontrado": dict(
        titulo="Página não encontrada",
        msg="O endereço digitado não existe no Transcritor.",
        dicas=[
            "Confira se o endereço está certo: <code>http://127.0.0.1:5000</code>.",
            "Use o botão abaixo para voltar à tela inicial.",
        ],
    ),
}

# Dados prontos para o front-end (id -> título, mensagem, arte)
CATALOGO = {k: {**v, "arte": ARTES[k]} for k, v in ERROS.items()}


def classificar(exc: Exception) -> str:
    """Traduz uma exceção da transcrição para um dos tipos acima."""
    nome = type(exc).__name__.lower()
    txt = str(exc).lower()
    if any(s in nome + txt for s in ("localentrynotfound", "connection", "offline", "huggingface", "snapshot", "timeout", "max retries")):
        return "modelo"
    if any(s in nome + txt for s in ("invaliddata", "invalid data", "avError".lower(), "no audio", "could not open", "moov atom", "demuxer")):
        return "formato"
    return "falha"
