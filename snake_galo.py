import json
import math
import os
import random
import sys

import pygame

LARGURA_TELA, ALTURA_TELA = 960, 540
CELULA = 30
COLUNAS, LINHAS = 28, 15
HUD = 64
TAB_W, TAB_H = COLUNAS * CELULA, LINHAS * CELULA
X0 = (LARGURA_TELA - TAB_W) // 2
Y0 = HUD + (ALTURA_TELA - HUD - TAB_H) // 2
TAM_CABECA = 46

PASTA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_RECORDES = os.path.join(PASTA, "recordes.json")
ARQUIVO_GALO = os.path.join(PASTA, "galo.png")

DIFICULDADES = {"Fácil": (6, 14), "Normal": (9, 20), "Difícil": (13, 28)}
NOMES_DIF = list(DIFICULDADES)

FUNDO = (24, 26, 33)
FUNDO_TAB = (22, 24, 31)
GRADE = (32, 35, 44)
PAINEL = (30, 33, 42)
LINHA_PAINEL = (60, 66, 82)
BOTAO = (38, 42, 56)
BORDA_BOTAO = (70, 76, 96)
TEXTO = (235, 235, 240)
CINZA = (165, 165, 180)
DESTAQUE = (255, 205, 90)
VERMELHO = (205, 45, 50)
PELE_CLARA = (210, 175, 105)
PELE_ESCURA = (140, 108, 55)
CONTORNO = (95, 68, 28)
BARRIGA = (238, 224, 180)

CIMA, BAIXO, ESQ, DIR = (0, -1), (0, 1), (-1, 0), (1, 0)
TECLAS = {
    pygame.K_UP: CIMA, pygame.K_w: CIMA,
    pygame.K_DOWN: BAIXO, pygame.K_s: BAIXO,
    pygame.K_LEFT: ESQ, pygame.K_a: ESQ,
    pygame.K_RIGHT: DIR, pygame.K_d: DIR,
}


def carregar_recordes():
    try:
        with open(ARQUIVO_RECORDES, encoding="utf-8") as f:
            dados = json.load(f)
            return {k: int(dados.get(k, 0)) for k in NOMES_DIF}
    except (OSError, ValueError, TypeError):
        return {k: 0 for k in NOMES_DIF}


def salvar_recordes(recordes):
    try:
        with open(ARQUIVO_RECORDES, "w", encoding="utf-8") as f:
            json.dump(recordes, f, ensure_ascii=False)
    except OSError:
        pass


def galo_reserva():
    s = pygame.Surface((128, 128), pygame.SRCALPHA)
    pygame.draw.polygon(s, VERMELHO, [(40, 40), (36, 14), (54, 28), (66, 6), (80, 28), (96, 16), (98, 46)])
    pygame.draw.circle(s, (245, 240, 230), (68, 72), 44)
    pygame.draw.polygon(s, (250, 215, 0), [(26, 64), (2, 74), (26, 84)])
    pygame.draw.ellipse(s, VERMELHO, (20, 84, 26, 36))
    pygame.draw.circle(s, (20, 20, 20), (48, 62), 6)
    return s


def carregar_galo():
    try:
        return pygame.image.load(ARQUIVO_GALO).convert_alpha()
    except (pygame.error, OSError):
        return galo_reserva()


def criar_cabecas(img):
    base = pygame.transform.smoothscale(img, (TAM_CABECA, TAM_CABECA))
    return {
        ESQ: base,
        DIR: pygame.transform.flip(base, True, False),
        CIMA: pygame.transform.rotate(base, -90),
        BAIXO: pygame.transform.rotate(base, 90),
    }


def misturar(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def centro_celula(c):
    return X0 + c[0] * CELULA + CELULA // 2, Y0 + c[1] * CELULA + CELULA // 2


def fonte_titulo(tam):
    for nome in ("arialblack", "impact"):
        caminho = pygame.font.match_font(nome)
        if caminho:
            return pygame.font.Font(caminho, tam)
    return pygame.font.SysFont("trebuchetms,verdana,arial,dejavusans", tam, bold=True)


def criar_fontes():
    familia = "segoeui,trebuchetms,verdana,arial,dejavusans"
    return {
        "titulo": fonte_titulo(66),
        "grande": fonte_titulo(46),
        "botao": pygame.font.SysFont(familia, 26, bold=True),
        "normal": pygame.font.SysFont(familia, 24),
        "pequena": pygame.font.SysFont(familia, 18),
    }


def seta(tela, cor, x, y, sentido):
    if sentido > 0:
        pontos = [(x - 5, y - 9), (x + 7, y), (x - 5, y + 9)]
    else:
        pontos = [(x + 5, y - 9), (x - 7, y), (x + 5, y + 9)]
    pygame.draw.polygon(tela, cor, pontos)


def painel_mensagem(tela, fontes, titulo, linhas):
    veu = pygame.Surface((LARGURA_TELA, ALTURA_TELA), pygame.SRCALPHA)
    veu.fill((0, 0, 0, 160))
    tela.blit(veu, (0, 0))

    caixa = pygame.Rect(0, 0, 640, 130 + 38 * len(linhas))
    caixa.center = (LARGURA_TELA // 2, ALTURA_TELA // 2)
    pygame.draw.rect(tela, PAINEL, caixa, border_radius=20)
    pygame.draw.rect(tela, DESTAQUE, caixa, 3, border_radius=20)

    t = fontes["grande"].render(titulo, True, DESTAQUE)
    tela.blit(t, (caixa.centerx - t.get_width() // 2, caixa.top + 22))
    y = caixa.top + 22 + t.get_height() + 14
    for texto, cor in linhas:
        s = fontes["normal"].render(texto, True, cor)
        tela.blit(s, (caixa.centerx - s.get_width() // 2, y))
        y += 38


class Jogo:
    def __init__(self, dificuldade, atravessa_paredes, recordes, cabecas):
        self.dificuldade = dificuldade
        self.atravessa = atravessa_paredes
        self.recordes = recordes
        self.cabecas = cabecas
        self.fps_ini, self.fps_max = DIFICULDADES[dificuldade]
        self.fundo = self.criar_fundo()
        self.reiniciar()

    def criar_fundo(self):
        s = pygame.Surface((LARGURA_TELA, ALTURA_TELA))
        s.fill(FUNDO)
        pygame.draw.rect(s, PAINEL, (0, 0, LARGURA_TELA, HUD))
        pygame.draw.line(s, LINHA_PAINEL, (0, HUD), (LARGURA_TELA, HUD), 2)
        pygame.draw.rect(s, FUNDO_TAB, (X0, Y0, TAB_W, TAB_H))
        for x in range(COLUNAS):
            for y in range(LINHAS):
                if (x + y) % 2 == 0:
                    pygame.draw.rect(s, GRADE, (X0 + x * CELULA, Y0 + y * CELULA, CELULA, CELULA))
        cor = (55, 105, 80) if self.atravessa else (110, 80, 42)
        pygame.draw.rect(s, cor, (X0 - 4, Y0 - 4, TAB_W + 8, TAB_H + 8), 4, border_radius=4)
        return s

    def reiniciar(self):
        cx, cy = COLUNAS // 2, LINHAS // 2
        self.cobra = [(cx, cy), (cx - 1, cy), (cx - 2, cy), (cx - 3, cy)]
        self.direcao = DIR
        self.fila_direcoes = []
        self.pontos = 0
        self.fim = False
        self.pausado = False
        self.novo_recorde = False
        self.comida = self.nova_comida()

    def nova_comida(self):
        livres = [(x, y) for x in range(COLUNAS) for y in range(LINHAS)
                  if (x, y) not in self.cobra]
        return random.choice(livres) if livres else None

    def virar(self, nova):
        ultima = self.fila_direcoes[-1] if self.fila_direcoes else self.direcao
        if (nova[0] + ultima[0], nova[1] + ultima[1]) != (0, 0) and nova != ultima:
            if len(self.fila_direcoes) < 3:
                self.fila_direcoes.append(nova)

    def fps(self):
        return min(self.fps_max, self.fps_ini + self.pontos // 5)

    def atualizar(self):
        if self.fim or self.pausado:
            return
        if self.fila_direcoes:
            self.direcao = self.fila_direcoes.pop(0)

        hx, hy = self.cobra[0]
        nx, ny = hx + self.direcao[0], hy + self.direcao[1]
        if self.atravessa:
            nx, ny = nx % COLUNAS, ny % LINHAS
        nova_cabeca = (nx, ny)

        comeu = nova_cabeca == self.comida
        corpo = self.cobra if comeu else self.cobra[:-1]
        fora = not (0 <= nx < COLUNAS and 0 <= ny < LINHAS)

        if fora or nova_cabeca in corpo:
            self.fim = True
            if self.pontos > self.recordes[self.dificuldade]:
                self.recordes[self.dificuldade] = self.pontos
                self.novo_recorde = True
                salvar_recordes(self.recordes)
            return

        self.cobra.insert(0, nova_cabeca)
        if comeu:
            self.pontos += 1
            self.comida = self.nova_comida()
            if self.comida is None:
                self.fim = True
        else:
            self.cobra.pop()

    def desenhar_comida(self, tela):
        if not self.comida:
            return
        cx, cy = centro_celula(self.comida)
        pulso = math.sin(pygame.time.get_ticks() / 150) * 1.5
        rect = pygame.Rect(0, 0, int(15 + pulso), int(21 + pulso))
        rect.center = (cx, cy)
        pygame.draw.ellipse(tela, (250, 205, 50), rect)
        pygame.draw.ellipse(tela, (200, 140, 20), rect, 2)
        pygame.draw.ellipse(tela, (255, 240, 160), (cx - 4, cy - 7, 4, 7))

    def desenhar_cobra(self, tela):
        n = len(self.cobra)
        for i in range(n - 1, 0, -1):
            seg = self.cobra[i]
            cx, cy = centro_celula(seg)
            t = i / max(1, n - 1)
            cor = misturar(PELE_CLARA, PELE_ESCURA, t)

            tam = CELULA
            if n > 6 and i >= n - 3:
                tam = max(CELULA - 6 * (i - (n - 4)), 10)
            rect = pygame.Rect(0, 0, tam, tam)
            rect.center = (cx, cy)
            pygame.draw.rect(tela, cor, rect, border_radius=11)
            pygame.draw.circle(tela, misturar(cor, CONTORNO, 0.35), (cx, cy), max(2, tam // 6))

            ant = self.cobra[i - 1]
            horizontal = ant[0] != seg[0]
            if i % 2 == 1 and tam >= 16:
                if horizontal:
                    pygame.draw.rect(tela, BARRIGA, (cx - 2, cy - tam // 2 + 4, 5, tam - 8), border_radius=2)
                else:
                    pygame.draw.rect(tela, BARRIGA, (cx - tam // 2 + 4, cy - 2, tam - 8, 5), border_radius=2)
            pygame.draw.rect(tela, CONTORNO, rect, 1, border_radius=11)

        cab = self.cabecas[self.direcao]
        hx, hy = centro_celula(self.cobra[0])
        centro = (hx + self.direcao[0] * 4, hy + self.direcao[1] * 4)
        tela.blit(cab, cab.get_rect(center=centro))

    def desenhar_hud(self, tela, fontes):
        pontos = fontes["normal"].render(f"Pontos: {self.pontos}", True, TEXTO)
        tela.blit(pontos, (24, HUD // 2 - pontos.get_height() // 2))

        modo = "Atravessam" if self.atravessa else "Mortais"
        meio = fontes["pequena"].render(f"{self.dificuldade}   |   Paredes: {modo}", True, CINZA)
        tela.blit(meio, (LARGURA_TELA // 2 - meio.get_width() // 2, HUD // 2 - meio.get_height() // 2))

        rec = fontes["normal"].render(f"Recorde: {self.recordes[self.dificuldade]}", True, DESTAQUE)
        tela.blit(rec, (LARGURA_TELA - rec.get_width() - 24, HUD // 2 - rec.get_height() // 2))

    def desenhar(self, tela, fontes):
        tela.blit(self.fundo, (0, 0))
        self.desenhar_comida(tela)
        self.desenhar_cobra(tela)
        self.desenhar_hud(tela, fontes)

        if self.pausado:
            painel_mensagem(tela, fontes, "PAUSADO",
                            [("P continua   |   ESC volta ao menu", CINZA)])
        elif self.fim:
            linhas = [(f"Pontos: {self.pontos}", TEXTO)]
            if self.novo_recorde:
                linhas.append(("Novo recorde!", DESTAQUE))
            linhas.append(("ESPAÇO joga de novo   |   ESC volta ao menu", CINZA))
            painel_mensagem(tela, fontes, "GAME OVER", linhas)


class Menu:
    ITENS = ["Jogar", "Dificuldade", "Paredes", "Tela", "Sair"]

    def __init__(self, galo, fontes):
        self.sel = 0
        self.dif = 1
        self.atravessa = False
        self.cheia = False
        self.galo = galo
        self.fontes = fontes
        self.fundo = self.criar_fundo()
        self.titulo = fontes["titulo"].render("GALO COBRA", True, DESTAQUE)
        self.sombra = fontes["titulo"].render("GALO COBRA", True, (10, 10, 14))
        self.subtitulo = fontes["normal"].render("Coma o milho. Cresça. Não se morda.", True, CINZA)

    def criar_fundo(self):
        s = pygame.Surface((LARGURA_TELA, ALTURA_TELA))
        s.fill(FUNDO)
        passos = 14
        for k in range(passos):
            raio = 210 - k * 13
            cor = misturar(FUNDO, (72, 56, 30), k / (passos - 1))
            pygame.draw.circle(s, cor, (250, 310), raio)

        xadrez = pygame.Surface((LARGURA_TELA, ALTURA_TELA), pygame.SRCALPHA)
        for x in range(0, LARGURA_TELA, 30):
            for y in range(0, ALTURA_TELA, 30):
                if (x // 30 + y // 30) % 2 == 0:
                    xadrez.fill((255, 255, 255, 8), (x, y, 30, 30))
        s.blit(xadrez, (0, 0))
        return s

    def valor(self, i):
        if i == 1:
            return NOMES_DIF[self.dif]
        if i == 2:
            return "Atravessam" if self.atravessa else "Mortais"
        if i == 3:
            return "Cheia" if self.cheia else "Janela"
        return None

    def mudar(self, passo):
        if self.sel == 1:
            self.dif = (self.dif + passo) % len(NOMES_DIF)
        elif self.sel == 2:
            self.atravessa = not self.atravessa

    def tratar_tecla(self, tecla):
        total = len(self.ITENS)
        if tecla in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % total
        elif tecla in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % total
        elif tecla in (pygame.K_LEFT, pygame.K_a):
            if self.sel == 3:
                return "tela"
            self.mudar(-1)
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            if self.sel == 3:
                return "tela"
            self.mudar(1)
        elif tecla in (pygame.K_RETURN, pygame.K_SPACE):
            if self.sel == 0:
                return "jogar"
            if self.sel == 3:
                return "tela"
            if self.sel == 4:
                return "sair"
            self.mudar(1)
        elif tecla == pygame.K_ESCAPE:
            return "sair"
        return None

    def desenhar(self, tela, recordes):
        f = self.fontes
        tela.blit(self.fundo, (0, 0))
        t = pygame.time.get_ticks()

        balanco = math.sin(t / 450) * 7
        inclina = math.sin(t / 700) * 4
        sombra = pygame.Surface((180, 26), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 90), sombra.get_rect())
        tela.blit(sombra, sombra.get_rect(center=(250, int(455 + balanco * 0.3))))
        galo = pygame.transform.rotozoom(self.galo, inclina, 1)
        tela.blit(galo, galo.get_rect(center=(250, int(300 + balanco))))

        cx = LARGURA_TELA // 2
        tela.blit(self.sombra, (cx - self.titulo.get_width() // 2 + 4, 34 + 4))
        tela.blit(self.titulo, (cx - self.titulo.get_width() // 2, 34))
        tela.blit(self.subtitulo,
                  (cx - self.subtitulo.get_width() // 2, 34 + self.titulo.get_height() + 4))

        for i, nome in enumerate(self.ITENS):
            ativo = i == self.sel
            rect = pygame.Rect(500, 165 + 60 * i, 400, 50)
            if ativo:
                rect.x += 12
                pygame.draw.rect(tela, DESTAQUE, rect, border_radius=14)
                cor_texto = cor_seta = (35, 26, 8)
            else:
                pygame.draw.rect(tela, BOTAO, rect, border_radius=14)
                pygame.draw.rect(tela, BORDA_BOTAO, rect, 2, border_radius=14)
                cor_texto, cor_seta = TEXTO, DESTAQUE

            rotulo = f["botao"].render(nome, True, cor_texto)
            valor = self.valor(i)
            if valor is None:
                tela.blit(rotulo, (rect.centerx - rotulo.get_width() // 2,
                                   rect.centery - rotulo.get_height() // 2))
            else:
                tela.blit(rotulo, (rect.x + 24, rect.centery - rotulo.get_height() // 2))
                v = f["botao"].render(valor, True, cor_texto)
                vx = rect.right - 110
                tela.blit(v, (vx - v.get_width() // 2, rect.centery - v.get_height() // 2))
                seta(tela, cor_seta, vx - 86, rect.centery, -1)
                seta(tela, cor_seta, vx + 86, rect.centery, 1)

        nome_dif = NOMES_DIF[self.dif]
        rec = f["normal"].render(f"Recorde ({nome_dif}): {recordes[nome_dif]}", True, DESTAQUE)
        tela.blit(rec, (700 - rec.get_width() // 2, 466))

        dica = f["pequena"].render(
            "Setas: navegar e mudar   |   ENTER: escolher   |   F: tela cheia   |   ESC: sair",
            True, CINZA)
        tela.blit(dica, (cx - dica.get_width() // 2, 512))


def alternar_tela(menu):
    pygame.display.toggle_fullscreen()
    menu.cheia = not menu.cheia


def main():
    pygame.init()
    pygame.display.set_caption("Galo Cobra")
    tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA), pygame.SCALED | pygame.RESIZABLE)
    relogio = pygame.time.Clock()

    fontes = criar_fontes()
    img = carregar_galo()
    cabecas = criar_cabecas(img)
    galo_grande = pygame.transform.smoothscale(img, (280, 280))

    recordes = carregar_recordes()
    menu = Menu(galo_grande, fontes)
    jogo = None
    estado = "menu"

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type != pygame.KEYDOWN:
                continue

            if evento.key in (pygame.K_F11, pygame.K_f):
                alternar_tela(menu)
                continue

            if estado == "menu":
                acao = menu.tratar_tecla(evento.key)
                if acao == "sair":
                    pygame.quit()
                    sys.exit()
                if acao == "tela":
                    alternar_tela(menu)
                if acao == "jogar":
                    jogo = Jogo(NOMES_DIF[menu.dif], menu.atravessa, recordes, cabecas)
                    estado = "jogo"
            else:
                if evento.key == pygame.K_ESCAPE:
                    estado = "menu"
                elif evento.key in TECLAS and not jogo.fim and not jogo.pausado:
                    jogo.virar(TECLAS[evento.key])
                elif evento.key == pygame.K_p and not jogo.fim:
                    jogo.pausado = not jogo.pausado
                elif evento.key in (pygame.K_SPACE, pygame.K_RETURN) and jogo.fim:
                    jogo.reiniciar()

        if estado == "menu":
            menu.desenhar(tela, recordes)
            pygame.display.flip()
            relogio.tick(60)
        else:
            jogo.atualizar()
            jogo.desenhar(tela, fontes)
            pygame.display.flip()
            relogio.tick(jogo.fps())


if __name__ == "__main__":
    main()