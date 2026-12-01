import socket
import json
import base64
import io
import os

from PIL import Image

RECEPITOR = "127.0.0.1"
PORTA = 5200

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind((RECEPITOR, PORTA))
servidor.listen(1)

print("\nRodando o servidor 2\n")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOME_ARQUIVO = os.path.join(BASE_DIR, "Cliente e historico", "cache_em_disco.txt")
PASTA_IMAGENS = os.path.join(BASE_DIR, "imagens")
TAMANHO_MAXIMO_CACHE = 125
index_cache = 0

def verificaArquivo(operacao):
    if not os.path.exists(NOME_ARQUIVO):
        return False
    with open(NOME_ARQUIVO, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha_limpa = linha.strip()
            if ":" in linha_limpa:
                operadores, resultado = linha_limpa.split(":", 1)
                if operadores == operacao:
                    return resultado
            
    return False

def insereOperacaoCacheServidor(operacao):
    global index_cache
    nova_linha = operacao + "\n"

    # Cria o arquivo caso ainda nao exista
    if not os.path.exists(NOME_ARQUIVO):
        os.makedirs(os.path.dirname(NOME_ARQUIVO), exist_ok=True)
        with open(NOME_ARQUIVO, "w", encoding="utf-8") as arquivo:
            arquivo.write(nova_linha)
        index_cache = 1
        return

    with open(NOME_ARQUIVO, "r+", encoding="utf-8") as arquivo:
        linhas = [linha for linha in arquivo.readlines() if linha.strip()]
        tamanho_arquivo = os.path.getsize(NOME_ARQUIVO)

        # Enquanto nao atingir 125 bytes, adiciona a nova operacao ao final
        if tamanho_arquivo < TAMANHO_MAXIMO_CACHE or not linhas:
            linhas.append(nova_linha)
            index_cache = len(linhas)
        else:
            # Quando atingir 125 bytes e chegar ao fim, o index volta para a linha 0
            if index_cache >= len(linhas):
                index_cache = 0

            # Sobrescreve a operacao no index atual e incrementa para a proxima
            linhas[index_cache] = nova_linha
            index_cache += 1

        arquivo.seek(0)
        arquivo.writelines(linhas)
        arquivo.truncate()

def padronizaOperacao(var1:str, operador:str, var2:str, resultado:str):
    return str(var1) + str(operador) + str(var2) + ":" + str(resultado)

def cache_servidor_max_size(operacaoDesejada):
    def verificaCache(var1, operador, var2):
        #Verifica se a operacao ja foi realizada no arquivo. Retorna o resultado se encontrar ou False caso nao encontre.
        resultado = verificaArquivo(str(var1) + operador + str(var2))

        #Se nao houver a operacao no arquivo, insere ela ao final.
        if resultado == False:
            resultado = operacaoDesejada(var1, operador, var2)
            print(f"\nInserido no cache do servidor: {resultado}\n")
            insereOperacaoCacheServidor(padronizaOperacao(var1, operador, var2, resultado))
            return resultado
        else:
            print(f"\nCache do servidor usado para a expressao: {resultado}\n")
            return resultado
    
    return verificaCache

@cache_servidor_max_size
def soma(a:float, operador:str, b:float):
    return a+b

@cache_servidor_max_size
def subtracao(a:float, operador:str, b:float):
    return a-b

@cache_servidor_max_size
def multiplicacao(a:float, operador:str, b:float):
    return a*b

@cache_servidor_max_size
def divisaoResto(a:float, operador:str, b:float):
    return a/b

@cache_servidor_max_size
def divisaoProduto(a:float, operador:str, b:float):
    return a%b

#Obtem os dados do dicionario enviados pelo cliente.
def obterDados():
    dados_recebidos = b""
    while not dados_recebidos.endswith(b"\n"):
        bloco = conexao.recv(4096)
        if not bloco:
            break
        dados_recebidos += bloco
    return dados_recebidos

while True:
    try:
        conexao, endereco = servidor.accept()

        dados = obterDados()
        dicionario_recebido = json.loads(dados.decode("utf-8"))

        valores = dicionario_recebido.get("operacao")
        var1 = int(dicionario_recebido.get("x",0))
        var2 = int(dicionario_recebido.get("y",0))
        imagem_nome = dicionario_recebido.get("imagem_nome")
        imagem_cod64 = dicionario_recebido.get("imagem_bytes")
        
        resultado=0

        match valores:
            case "+":
                print("\nRodou soma\n")
                resultado = soma(var1, "+", var2)
            case "-":
                print("\nRodou subtracao\n")
                resultado = subtracao(var1, "-", var2)
            case "%":
                print("\nRodou divisao por resto\n")
                resultado = divisaoResto(var1, "%", var2)
            case "/":
                print("\nRodou divisao por produto\n")
                resultado = divisaoProduto(var1, "/", var2)
            case "*":
                print("\nRodou multiplicacao \n")
                resultado = multiplicacao(var1, "*", var2)
            case "redimensionar":
                print("\nImagem redimensionada\n")
                if var1 <= 0 or var2 <= 0:
                    resultado = "Dimensões inválidas"
                else:
                    # Converte a string para bytes
                    imagem_bytes = base64.b64decode(imagem_cod64)

                    # Converte os bytes recebidos em uma imagem abrindo-os com o Pillow
                    imagem = Image.open(io.BytesIO(imagem_bytes))

                    # Redimensiona a imagem para a largura (x) e altura (y) informadas
                    # O método resize espera uma tupla com (largura, altura)
                    imagem_redimensionada = imagem.resize((var1, var2))
                    if imagem_redimensionada.mode in ("RGBA", "P", "LA") and imagem_nome.lower().endswith((".jpg", ".jpeg")):
                        imagem_redimensionada = imagem_redimensionada.convert("RGB")

                    # Salva a nova imagem com o tamanho alterado na pasta imagens
                    caminho_destino = imagem_nome if os.path.isabs(imagem_nome) else os.path.join(PASTA_IMAGENS, os.path.basename(imagem_nome))
                    os.makedirs(os.path.dirname(caminho_destino), exist_ok=True)
                    imagem_redimensionada.save(caminho_destino)
                    resultado = "Imagem redimensionada"
                
            case _:
                resultado = "Invalido"
                

        resultado_bytes = str(resultado).encode("utf-8")
        conexao.sendall(resultado_bytes)
    
    except Exception as e:
        print(f"Erro ao processar requisição(Operação 2): {e}")
        
    finally:
        # Fecha a conexão com este cliente específico, mas o loop continua aberto para o próximo
        conexao.close()
