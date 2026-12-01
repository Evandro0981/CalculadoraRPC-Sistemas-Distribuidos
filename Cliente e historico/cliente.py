import socket
import json
import base64
import os
from datetime import datetime

from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_IMAGENS = os.path.join(BASE_DIR, "imagens")

class CalculadoraRPC:
    def __init__(self, ip_servidor_nomeacao, porta_servidor_nomeacao):
        '''
            Atribui o IP para o servidor de nomeação.
        '''
        self.ip_servidor_nomeacao = ip_servidor_nomeacao
        self.porta_servidor_nomeacao = porta_servidor_nomeacao
        self.x=0
        self.y=0
        self.cache_cliente={}
        self.cache_tempo={}
        self.LIMITE_CACHE=10

    def realizar_operacao(self, expressao):
        expressao = expressao.strip()
        if "redimensionar" in expressao:
            operador_encontrado = "redimensionar"
            partes = expressao.split("redimensionar", 1)
            self.a = partes[0].strip()
            self.b = partes[1].strip()
        else:
            separadores = ("*", "/", "%", "+", "-")
            operador_encontrado = None
            posicao_operador = -1
            for sep in separadores:
                idx = expressao.find(sep, 1)
                if idx != -1:
                    operador_encontrado = sep
                    posicao_operador = idx
                    break

            if operador_encontrado is None:
                return -1

            self.a = expressao[:posicao_operador].strip()
            self.b = expressao[posicao_operador + 1:].strip()
            try:
                int(self.a)
                int(self.b)
            except ValueError:
                return -1

        self.operador_atual = operador_encontrado
        resultado = 0
        match operador_encontrado:
            case "+": 
                resultado = self.soma()
            case "-":
                resultado = self.subtracao()
            case "*":
                resultado = self.multiplicacao()
            case "/":
                resultado = self.divisaoProduto()
            case "%":
                resultado = self.divisaoResto()
            case "redimensionar":
                largura = int(self.a) if self.a.isdigit() else 100
                altura = int(self.b) if self.b.isdigit() else 100
                caminho_origem = os.path.join(PASTA_IMAGENS, "imagem.jpg")
                caminho_destino = os.path.join(PASTA_IMAGENS, "imagemRedimencionada.jpg")
                resultado = self.redimencionar_imagem(caminho_origem, caminho_destino, largura, altura)
            
        return resultado

    def decoratorDaCalculadora(operacaoDesejada):
        def operacoesDecorator(self):
            operacao_realizada = f"{self.a}{self.operador_atual}{self.b}"
            agora = datetime.now()
            print("Cache:\n")
            print(self.cache_cliente)
            print("\n")

            ''' Verifica se a expressão estourou o limite de tempo em cache;
                caso tenha estourado, remove aquele cache específico e recalcula.
            '''
            if operacao_realizada in self.cache_cliente:
                momento_inicial = self.cache_tempo.get(operacao_realizada)
                if momento_inicial is not None:
                    if isinstance(momento_inicial, str):
                        momento_inicial = datetime.strptime(momento_inicial, "%Y-%m-%d %H:%M:%S")
                    passaram_segundos = (agora - momento_inicial).total_seconds()
                    if passaram_segundos > self.LIMITE_CACHE:
                        del self.cache_cliente[operacao_realizada]
                        self.cache_tempo.pop(operacao_realizada, None)

            if operacao_realizada in self.cache_cliente:
                print("CACHE UTILIZADO!!!\n")
                return self.cache_cliente[operacao_realizada]

            resultado = operacaoDesejada(self)
            self.cache_cliente[operacao_realizada] = resultado
            self.cache_tempo[operacao_realizada] = agora
            return resultado
        return operacoesDecorator
            
    #Envia a operacao para o Servidor desejado
    def enviarOperacaoTexto(self, ip_destino, porta_destino_original, operacao):
        porta_destino = int(porta_destino_original)
        dados = {
            "operacao": operacao,
            "x": self.a,
            "y": self.b,
            "imagem_nome": "-",
            "imagem_bytes": "-"
        }
        #Se conecta com o servidor disponivel.
        self.cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.cliente.connect((ip_destino, porta_destino))
        
        dados_json = json.dumps(dados)+"\n"

        #Envia os dados para o servidor
        self.cliente.sendall(dados_json.encode("utf-8"))

    #Recebe o resultado da operação feito no servidor
    def resultadoOperacao(self):
        resultado = self.cliente.recv(1024).decode("utf-8")
        self.cliente.close()
        return resultado

    def contatoComServidorNomeacao(self, operacao):
        '''
            Abre conexao com o servidor de nomeacao e retorna o servidor livre para uso.
        '''
        self.cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.cliente.connect((self.ip_servidor_nomeacao, self.porta_servidor_nomeacao))
        
        #Codifica os dados para envio.
        operacao_cod = operacao.encode("utf-8")
        self.cliente.sendall(operacao_cod)
        porta_ip_operacao = self.cliente.recv(1024).decode("utf-8")
        resultado = porta_ip_operacao.split(":")
        
        #Fecha a conexao e retorna uma lista com IP e porta.
        self.cliente.close()
        return resultado

    @decoratorDaCalculadora
    def soma(self):
        #Pede ao metodo "operacaoDesejada" para que retorne uma lista com o IP e porta.
        ip_porta = self.contatoComServidorNomeacao("+")

        self.enviarOperacaoTexto(ip_porta[0], ip_porta[1], "+")
        resultado = self.resultadoOperacao()
        
        return resultado

    @decoratorDaCalculadora 
    def subtracao(self):
        #Pede ao metodo "operacaoDesejada" para que retorne uma lista com o IP e porta.
        ip_porta = self.contatoComServidorNomeacao("-")

        self.enviarOperacaoTexto(ip_porta[0], ip_porta[1], "-")
        resultado = self.resultadoOperacao()

        return resultado

    @decoratorDaCalculadora 
    def divisaoProduto(self):
        #Pede ao metodo "operacaoDesejada" para que retorne uma lista com o IP e porta.
        ip_porta = self.contatoComServidorNomeacao("/")

        self.enviarOperacaoTexto(ip_porta[0], ip_porta[1], "/")
        resultado = self.resultadoOperacao()

        return resultado

    @decoratorDaCalculadora
    def multiplicacao(self):
        #Pede ao metodo "operacaoDesejada" para que retorne uma lista com o IP e porta.
        ip_porta = self.contatoComServidorNomeacao("*")

        self.enviarOperacaoTexto(ip_porta[0], ip_porta[1], "*")
        resultado = self.resultadoOperacao()
        
        return resultado

    @decoratorDaCalculadora
    def divisaoResto(self):
        #Pede ao metodo "operacaoDesejada" para que retorne uma lista com o IP e porta.
        ip_porta = self.contatoComServidorNomeacao("%")

        self.enviarOperacaoTexto(ip_porta[0], ip_porta[1], "%")
        resultado = self.resultadoOperacao()

        return resultado
    

    ''' Operações para mexer com a imagem '''
    
    def redimencionar_imagem(self, path_img_origin:str, path_img_dest, width:int, height:int):
        largura = int(width)
        altura = int(height)
        if largura <= 0 or altura <= 0:
            return "Dimensões inválidas! Largura e altura devem ser maiores que 0."
        if not os.path.isabs(path_img_origin) and not os.path.exists(path_img_origin):
            path_img_origin = os.path.join(PASTA_IMAGENS, os.path.basename(path_img_origin))
        if not os.path.isabs(path_img_dest) and not os.path.dirname(path_img_dest):
            path_img_dest = os.path.join(PASTA_IMAGENS, path_img_dest)
        ip_porta = self.contatoComServidorNomeacao("redimensionar")
        self.x = largura
        self.y = altura
        self.enviarOperacaoImagem(ip_porta[0], ip_porta[1], path_img_origin, path_img_dest)
        return self.resultadoOperacaoImagem()

    #Envia a operacao para o Servidor desejado para que possa receber a imagem
    def enviarOperacaoImagem(self, ip_destino, porta_destino_original, caminho_imagem, nome_imagem):
        porta_destino = int(porta_destino_original)
        
        # Converte para base 64.
        with open(caminho_imagem, "rb") as arquivo:
            bytes_imagem = arquivo.read()
            imagem_b64 = base64.b64encode(bytes_imagem).decode("utf-8")
            

        #Guarda informações da imagem
        dados = {
            "operacao": "redimensionar",
            "x": self.x,#largura
            "y": self.y,#altura
            "imagem_nome": nome_imagem,
            "imagem_bytes": imagem_b64
        }

        #Conecta com o servidor
        self.cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.cliente.connect((ip_destino, porta_destino))
        
        #Envia em formato json
        dados_json = json.dumps(dados) + "\n"
        self.cliente.sendall(dados_json.encode("utf-8"))
    
    #Recebe o resultado da operação feito no servidor
    def resultadoOperacaoImagem(self):
        resultado = self.cliente.recv(1024).decode("utf-8")
        self.cliente.close()
        return resultado
