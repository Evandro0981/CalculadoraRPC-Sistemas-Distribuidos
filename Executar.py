from html import unescape
from html.parser import HTMLParser
import os
import re
import sys
import threading
import time

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLIENTE_DIR = os.path.join(BASE_DIR, "Cliente e historico")
if CLIENTE_DIR not in sys.path:
    sys.path.insert(0, CLIENTE_DIR)

from cliente import CalculadoraRPC

SERVIDOR_NOMEACAO_IP = "127.0.0.1"
SERVIDOR_NOMEACAO_PORTA = 5000

CSS_ESTILO = b"""
window {
    background-color: #161824;
    color: #f1f3f9;
    font-family: Sans;
}

.card {
    background-color: #202336;
    border: 1px solid #303552;
    border-radius: 16px;
    padding: 20px;
}

.subcard {
    background-color: #262a42;
    border: 1px solid #363c5e;
    border-radius: 12px;
    padding: 12px;
}

.titulo {
    color: #ffffff;
    font-size: 20px;
    font-weight: bold;
}

.subtitulo {
    color: #a6acc8;
    font-size: 12px;
}

.rotulo {
    color: #d6daf0;
    font-size: 13px;
    font-weight: bold;
}

.destaque {
    color: #b794ff;
    font-size: 15px;
    font-weight: bold;
}

.tempo-badge {
    background-color: #2b244d;
    border: 1px solid #6c47ff;
    border-radius: 10px;
    color: #d8c7ff;
    font-size: 13px;
    font-weight: bold;
    padding: 8px 12px;
}

.erro {
    color: #ff7b8a;
    font-size: 13px;
    font-weight: bold;
}

entry {
    background-color: #151724;
    color: #ffffff;
    border: 1px solid #3a4066;
    border-radius: 10px;
    padding: 10px 12px;
    font-size: 14px;
}

entry:focus {
    border-color: #7c5cff;
}

button.btn-primario {
    background-image: linear-gradient(135deg, #7c4dff, #4c6ef5);
    background-color: #6c47ff;
    color: #ffffff;
    border: none;
    border-radius: 12px;
    padding: 12px 18px;
    font-size: 14px;
    font-weight: bold;
}

button.btn-primario:hover {
    background-image: linear-gradient(135deg, #8e63ff, #5e7dff);
}

button.btn-primario:disabled {
    opacity: 0.6;
}

button.btn-secundario {
    background-color: #2a2f4a;
    background-image: none;
    color: #e6e9f8;
    border: 1px solid #3f466e;
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: bold;
}

button.btn-secundario:hover {
    background-color: #343a5c;
}

textview, textview text {
    background-color: #151724;
    color: #e6e9f8;
    font-size: 13px;
}
"""


class UOLNoticiasParser(HTMLParser):
    """Extrai manchetes da página inicial do UOL usando apenas stdlib."""

    TAGS_IGNORADAS = {"script", "style", "noscript", "svg", "nav", "footer", "header"}
    TAGS_TITULO = {"h1", "h2", "h3"}
    TERMOS_IGNORADOS = (
        "assine",
        "bate-papo",
        "uol mail",
        "publicidade",
        "anuncie",
        "cadastre-se",
        "política de privacidade",
        "central de atendimento",
        "previsão do tempo",
        "veja mais",
        "leia mais",
    )

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self._ignorar_nivel = 0
        self._em_titulo = False
        self._em_link = False
        self._href_atual = ""
        self._buffer_titulo = []
        self._buffer_link = []
        self.noticias_titulos = []
        self.noticias_links = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.TAGS_IGNORADAS:
            self._ignorar_nivel += 1
            return
        if self._ignorar_nivel > 0:
            return

        attrs_dict = dict(attrs)
        if tag == "a":
            self._em_link = True
            self._href_atual = attrs_dict.get("href", "") or ""
            self._buffer_link = []
        if tag in self.TAGS_TITULO:
            self._em_titulo = True
            self._buffer_titulo = []

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.TAGS_IGNORADAS:
            if self._ignorar_nivel > 0:
                self._ignorar_nivel -= 1
            return
        if self._ignorar_nivel > 0:
            return

        if tag in self.TAGS_TITULO and self._em_titulo:
            texto = self._limpar_texto("".join(self._buffer_titulo))
            if self._eh_manchete_valida(texto):
                self.noticias_titulos.append((texto, self._href_atual))
            self._em_titulo = False
            self._buffer_titulo = []

        if tag == "a" and self._em_link:
            texto = self._limpar_texto("".join(self._buffer_link))
            if (
                "uol.com.br" in self._href_atual
                and self._eh_manchete_valida(texto)
            ):
                self.noticias_links.append((texto, self._href_atual))
            self._em_link = False
            self._href_atual = ""
            self._buffer_link = []

    def handle_data(self, data):
        if self._ignorar_nivel > 0:
            return
        if self._em_titulo:
            self._buffer_titulo.append(data)
        if self._em_link:
            self._buffer_link.append(data)

    def handle_entityref(self, name):
        self.handle_data(unescape(f"&{name};"))

    def handle_charref(self, name):
        self.handle_data(unescape(f"&#{name};"))

    @staticmethod
    def _limpar_texto(texto):
        return re.sub(r"\s+", " ", unescape(texto)).strip()

    def _eh_manchete_valida(self, texto):
        if len(texto) < 20 or len(texto.split()) < 4:
            return False
        texto_lower = texto.lower()
        return not any(termo in texto_lower for termo in self.TERMOS_IGNORADOS)


def pegar_noticias_uol(url="https://www.uol.com.br/", timeout=10):
    """Acessa a home do UOL, extrai as 5 primeiras notícias e mede o tempo gasto."""
    inicio = time.perf_counter()
    cabecalhos = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }

    resposta = requests.get(url, headers=cabecalhos, timeout=timeout)
    resposta.raise_for_status()
    if not resposta.encoding or resposta.encoding.lower() == "iso-8859-1":
        resposta.encoding = resposta.apparent_encoding or "utf-8"

    parser = UOLNoticiasParser()
    parser.feed(resposta.text)
    parser.close()

    noticias = []
    vistos = set()
    for titulo, link in parser.noticias_titulos + parser.noticias_links:
        chave = titulo.lower()
        if chave in vistos:
            continue
        vistos.add(chave)
        noticias.append((titulo, link))
        if len(noticias) == 5:
            break

    tempo_gasto = time.perf_counter() - inicio
    return noticias, tempo_gasto


def aplicar_estilo_global():
    provedor = Gtk.CssProvider()
    provedor.load_from_data(CSS_ESTILO)
    tela = Gdk.Screen.get_default()
    if tela is not None:
        Gtk.StyleContext.add_provider_for_screen(
            tela, provedor, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )


class JanelaOperacoesSimples(Gtk.Window):
    def __init__(self, calcula, rpc_lock):
        super().__init__(title="Operações Simples")
        self.calcula = calcula
        self.rpc_lock = rpc_lock
        self.set_default_size(460, 400)
        self.set_border_width(18)
        self.set_position(Gtk.WindowPosition.CENTER)

        cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cartao.get_style_context().add_class("card")
        self.add(cartao)

        titulo = Gtk.Label(label="Operações Simples", xalign=0)
        titulo.get_style_context().add_class("titulo")
        cartao.pack_start(titulo, False, False, 0)

        instrucao = Gtk.Label(
            label="Digite a operação desejada -> x*y, x+y, x-y, x/y, x%y",
            xalign=0,
        )
        instrucao.get_style_context().add_class("subtitulo")
        cartao.pack_start(instrucao, False, False, 0)

        linha_entrada = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entrada = Gtk.Entry()
        self.entrada.set_placeholder_text("Ex: 10+5")
        self.entrada.connect("activate", self._ao_calcular)
        linha_entrada.pack_start(self.entrada, True, True, 0)

        self.btn_calcular = Gtk.Button(label="Calcular")
        self.btn_calcular.get_style_context().add_class("btn-primario")
        self.btn_calcular.connect("clicked", self._ao_calcular)
        linha_entrada.pack_start(self.btn_calcular, False, False, 0)
        cartao.pack_start(linha_entrada, False, False, 0)

        caixa_resultado = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        caixa_resultado.get_style_context().add_class("subcard")
        self.lbl_resultado = Gtk.Label(label="Resposta: -", xalign=0)
        self.lbl_resultado.get_style_context().add_class("destaque")
        self.lbl_resultado.set_line_wrap(True)
        caixa_resultado.pack_start(self.lbl_resultado, False, False, 0)
        cartao.pack_start(caixa_resultado, False, False, 0)

        lbl_hist = Gtk.Label(label="Histórico", xalign=0)
        lbl_hist.get_style_context().add_class("rotulo")
        cartao.pack_start(lbl_hist, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.historico_buffer = Gtk.TextBuffer()
        historico_view = Gtk.TextView(buffer=self.historico_buffer)
        historico_view.set_editable(False)
        historico_view.set_cursor_visible(False)
        scroll.add(historico_view)
        cartao.pack_start(scroll, True, True, 0)

        self.show_all()

    def _ao_calcular(self, _widget):
        expressao = self.entrada.get_text().strip()
        if not expressao:
            self.lbl_resultado.set_text("Digite uma operação válida.")
            return

        self.btn_calcular.set_sensitive(False)
        self.lbl_resultado.set_text("Calculando...")

        def tarefa():
            try:
                with self.rpc_lock:
                    resultado = self.calcula.realizar_operacao(expressao)
                GLib.idle_add(self._exibir_resultado, expressao, resultado, None)
            except Exception as erro:
                GLib.idle_add(self._exibir_resultado, expressao, None, str(erro))

        threading.Thread(target=tarefa, daemon=True).start()

    def _exibir_resultado(self, expressao, resultado, erro):
        self.btn_calcular.set_sensitive(True)
        if erro is not None:
            self.lbl_resultado.set_text(
                f"Erro de conexão: {erro}\nVerifique se os servidores estão rodando."
            )
            return

        if resultado != -1:
            texto = f"Resposta: {resultado}"
            self.lbl_resultado.set_text(texto)
            fim = self.historico_buffer.get_end_iter()
            self.historico_buffer.insert(fim, f"{expressao} = {resultado}\n")
        else:
            self.lbl_resultado.set_text("Operação inválida!")


class JanelaNoticiasUOL(Gtk.Window):
    def __init__(self):
        super().__init__(title="Notícias UOL")
        self.set_default_size(580, 480)
        self.set_border_width(18)
        self.set_position(Gtk.WindowPosition.CENTER)

        cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cartao.get_style_context().add_class("card")
        self.add(cartao)

        cabecalho = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        titulo = Gtk.Label(label="5 Primeiras Notícias do UOL", xalign=0)
        titulo.get_style_context().add_class("titulo")
        cabecalho.pack_start(titulo, True, True, 0)

        self.btn_atualizar = Gtk.Button(label="Atualizar")
        self.btn_atualizar.get_style_context().add_class("btn-secundario")
        self.btn_atualizar.connect("clicked", lambda _w: self._carregar_noticias())
        cabecalho.pack_end(self.btn_atualizar, False, False, 0)
        cartao.pack_start(cabecalho, False, False, 0)

        self.lbl_tempo = Gtk.Label(label="Tempo gasto: buscando...", xalign=0)
        self.lbl_tempo.get_style_context().add_class("tempo-badge")
        cartao.pack_start(self.lbl_tempo, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.lista_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        scroll.add(self.lista_box)
        cartao.pack_start(scroll, True, True, 0)

        self.show_all()
        self._carregar_noticias()

    def _limpar_lista(self):
        for filho in self.lista_box.get_children():
            self.lista_box.remove(filho)

    def _carregar_noticias(self):
        self.btn_atualizar.set_sensitive(False)
        self.lbl_tempo.set_text("Buscando notícias na home do UOL...")
        self._limpar_lista()

        def tarefa():
            inicio = time.perf_counter()
            try:
                noticias, tempo_gasto = pegar_noticias_uol()
                GLib.idle_add(self._exibir_noticias, noticias, tempo_gasto, None)
            except Exception as erro:
                tempo_gasto = time.perf_counter() - inicio
                GLib.idle_add(self._exibir_noticias, [], tempo_gasto, str(erro))

        threading.Thread(target=tarefa, daemon=True).start()

    def _exibir_noticias(self, noticias, tempo_gasto, erro):
        self.btn_atualizar.set_sensitive(True)
        self._limpar_lista()
        self.lbl_tempo.set_text(f"Tempo gasto na operação: {tempo_gasto:.3f} segundos")

        if erro is not None:
            lbl_erro = Gtk.Label(
                label=f"Não foi possível acessar a home do UOL:\n{erro}",
                xalign=0,
            )
            lbl_erro.get_style_context().add_class("erro")
            lbl_erro.set_line_wrap(True)
            self.lista_box.pack_start(lbl_erro, False, False, 0)
            self.lista_box.show_all()
            return

        if not noticias:
            lbl_vazio = Gtk.Label(
                label="Nenhuma notícia encontrada na página inicial do UOL.",
                xalign=0,
            )
            lbl_vazio.get_style_context().add_class("subtitulo")
            self.lista_box.pack_start(lbl_vazio, False, False, 0)
            self.lista_box.show_all()
            return

        for idx, (titulo, link) in enumerate(noticias, start=1):
            item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            item.get_style_context().add_class("subcard")

            lbl_titulo = Gtk.Label(label=f"{idx}. {titulo}", xalign=0)
            lbl_titulo.get_style_context().add_class("rotulo")
            lbl_titulo.set_line_wrap(True)
            item.pack_start(lbl_titulo, False, False, 0)

            if link:
                lbl_link = Gtk.Label(label=link, xalign=0)
                lbl_link.get_style_context().add_class("subtitulo")
                lbl_link.set_line_wrap(True)
                lbl_link.set_selectable(True)
                item.pack_start(lbl_link, False, False, 0)

            self.lista_box.pack_start(item, False, False, 0)

        self.lista_box.show_all()


class JanelaRedimensionarImagem(Gtk.Window):
    def __init__(self, calcula, rpc_lock):
        super().__init__(title="Redimensionar Imagem")
        self.calcula = calcula
        self.rpc_lock = rpc_lock
        self.caminho_origem = os.path.join(BASE_DIR, "imagens", "imagem.jpg")
        self.caminho_destino = os.path.join(BASE_DIR, "imagens", "imagemRedimencionada.jpg")

        self.set_default_size(440, 430)
        self.set_border_width(18)
        self.set_position(Gtk.WindowPosition.CENTER)

        cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cartao.get_style_context().add_class("card")
        self.add(cartao)

        titulo = Gtk.Label(label="Redimensionar Imagem", xalign=0)
        titulo.get_style_context().add_class("titulo")
        cartao.pack_start(titulo, False, False, 0)

        subtitulo = Gtk.Label(
            label="Informe as proporções desejadas (largura e altura em pixels).",
            xalign=0,
        )
        subtitulo.get_style_context().add_class("subtitulo")
        subtitulo.set_line_wrap(True)
        cartao.pack_start(subtitulo, False, False, 0)

        linha_arquivo = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_arquivo = Gtk.Label(
            label=f"Imagem: {os.path.basename(self.caminho_origem)}",
            xalign=0,
        )
        self.lbl_arquivo.get_style_context().add_class("subtitulo")
        linha_arquivo.pack_start(self.lbl_arquivo, True, True, 0)

        btn_escolher = Gtk.Button(label="Alterar imagem")
        btn_escolher.get_style_context().add_class("btn-secundario")
        btn_escolher.connect("clicked", self._escolher_imagem)
        linha_arquivo.pack_end(btn_escolher, False, False, 0)
        cartao.pack_start(linha_arquivo, False, False, 0)

        lbl_largura = Gtk.Label(label="Largura (X):", xalign=0)
        lbl_largura.get_style_context().add_class("rotulo")
        cartao.pack_start(lbl_largura, False, False, 0)

        self.entrada_largura = Gtk.Entry()
        self.entrada_largura.set_placeholder_text("Ex: 200")
        cartao.pack_start(self.entrada_largura, False, False, 0)

        lbl_altura = Gtk.Label(label="Altura (Y):", xalign=0)
        lbl_altura.get_style_context().add_class("rotulo")
        cartao.pack_start(lbl_altura, False, False, 0)

        self.entrada_altura = Gtk.Entry()
        self.entrada_altura.set_placeholder_text("Ex: 200")
        self.entrada_altura.connect("activate", self._ao_redimensionar)
        cartao.pack_start(self.entrada_altura, False, False, 0)

        self.btn_redimensionar = Gtk.Button(label="Redimensionar")
        self.btn_redimensionar.get_style_context().add_class("btn-primario")
        self.btn_redimensionar.connect("clicked", self._ao_redimensionar)
        cartao.pack_start(self.btn_redimensionar, False, False, 0)

        caixa_status = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        caixa_status.get_style_context().add_class("subcard")
        self.lbl_status = Gtk.Label(label="Aguardando dimensões...", xalign=0)
        self.lbl_status.get_style_context().add_class("destaque")
        self.lbl_status.set_line_wrap(True)
        caixa_status.pack_start(self.lbl_status, False, False, 0)

        self.preview = Gtk.Image()
        caixa_status.pack_start(self.preview, False, False, 0)
        cartao.pack_start(caixa_status, True, True, 0)

        self.show_all()

    def _escolher_imagem(self, _widget):
        dialogo = Gtk.FileChooserDialog(
            title="Selecionar imagem",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialogo.add_buttons(
            Gtk.STOCK_CANCEL,
            Gtk.ResponseType.CANCEL,
            Gtk.STOCK_OPEN,
            Gtk.ResponseType.OK,
        )
        filtro = Gtk.FileFilter()
        filtro.set_name("Imagens")
        filtro.add_mime_type("image/*")
        dialogo.add_filter(filtro)

        if dialogo.run() == Gtk.ResponseType.OK:
            self.caminho_origem = dialogo.get_filename()
            self.lbl_arquivo.set_text(f"Imagem: {os.path.basename(self.caminho_origem)}")
        dialogo.destroy()

    def _ao_redimensionar(self, _widget):
        try:
            largura = int(self.entrada_largura.get_text().strip())
            altura = int(self.entrada_altura.get_text().strip())
        except ValueError:
            self.lbl_status.set_text("Informe números inteiros válidos para largura e altura.")
            return

        if largura <= 0 or altura <= 0:
            self.lbl_status.set_text("Largura e altura devem ser maiores que zero.")
            return

        if not os.path.exists(self.caminho_origem):
            self.lbl_status.set_text(f"Imagem não encontrada: {self.caminho_origem}")
            return

        self.btn_redimensionar.set_sensitive(False)
        self.lbl_status.set_text("Enviando imagem para o servidor...")

        def tarefa():
            try:
                with self.rpc_lock:
                    resposta = self.calcula.redimencionar_imagem(
                        self.caminho_origem,
                        self.caminho_destino,
                        largura,
                        altura,
                    )
                GLib.idle_add(self._exibir_resultado, resposta, largura, altura, None)
            except Exception as erro:
                GLib.idle_add(self._exibir_resultado, None, largura, altura, str(erro))

        threading.Thread(target=tarefa, daemon=True).start()

    def _exibir_resultado(self, resposta, largura, altura, erro):
        self.btn_redimensionar.set_sensitive(True)
        if erro is not None:
            self.lbl_status.set_text(
                f"Erro de conexão: {erro}\nVerifique se os servidores estão rodando."
            )
            return

        self.lbl_status.set_text(
            f"{resposta} ({largura}x{altura})\nSalva em: {os.path.relpath(self.caminho_destino, BASE_DIR)}"
        )
        if os.path.exists(self.caminho_destino):
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    self.caminho_destino, 180, 140, True
                )
                self.preview.set_from_pixbuf(pixbuf)
            except Exception:
                pass


class JanelaPrincipal(Gtk.Window):
    def __init__(self):
        super().__init__(title="Calculadora RPC")
        self.calcula = CalculadoraRPC(SERVIDOR_NOMEACAO_IP, SERVIDOR_NOMEACAO_PORTA)
        self.rpc_lock = threading.Lock()

        self.set_default_size(440, 380)
        self.set_border_width(22)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy", Gtk.main_quit)

        cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        cartao.get_style_context().add_class("card")
        self.add(cartao)

        titulo = Gtk.Label(label="Calculadora RPC", xalign=0)
        titulo.get_style_context().add_class("titulo")
        cartao.pack_start(titulo, False, False, 0)

        subtitulo = Gtk.Label(
            label="Sistemas Distribuídos • Escolha uma das opções abaixo",
            xalign=0,
        )
        subtitulo.get_style_context().add_class("subtitulo")
        cartao.pack_start(subtitulo, False, False, 0)

        btn_operacoes = Gtk.Button(label="Operações simples")
        btn_operacoes.get_style_context().add_class("btn-primario")
        btn_operacoes.connect("clicked", lambda _w: JanelaOperacoesSimples(self.calcula, self.rpc_lock))
        cartao.pack_start(btn_operacoes, False, False, 0)

        btn_uol = Gtk.Button(label="Pegar notícia UOL")
        btn_uol.get_style_context().add_class("btn-primario")
        btn_uol.connect("clicked", lambda _w: JanelaNoticiasUOL())
        cartao.pack_start(btn_uol, False, False, 0)

        btn_imagem = Gtk.Button(label="Redimensionar imagem")
        btn_imagem.get_style_context().add_class("btn-primario")
        btn_imagem.connect("clicked", lambda _w: JanelaRedimensionarImagem(self.calcula, self.rpc_lock))
        cartao.pack_start(btn_imagem, False, False, 0)

        rodape = Gtk.Label(
            label=f"Servidor de nomeação: {SERVIDOR_NOMEACAO_IP}:{SERVIDOR_NOMEACAO_PORTA}",
            xalign=0,
        )
        rodape.get_style_context().add_class("subtitulo")
        cartao.pack_end(rodape, False, False, 0)

        self.show_all()


def main():
    aplicar_estilo_global()
    JanelaPrincipal()
    Gtk.main()


if __name__ == "__main__":
    main()
