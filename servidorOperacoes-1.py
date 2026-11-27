import socket
import json
import base64
import io

from PIL import Image

RECEPITOR = "127.0.0.1"
PORTA = 5100

NOME_ARQUIVO = "cache_em_disco_servidor.txt"

def verificaArquivo(operacao):
    with open(NOME_ARQUIVO, "r") as arquivo:
        for linha in arquivo:
            if operacao in linha.strip():
                operadores, resultado = linha.strip().split(":")
                return resultado
            
    return False

def insereOperacaoCacheServidor(operacao):
    with open(NOME_ARQUIVO, "a") as arquivo:
        arquivo.write(operacao+"\n")     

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

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind((RECEPITOR, PORTA))
servidor.listen(1)

print("\nRodando o servidor 1\n")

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
                
                # Converte a string para bytes
                imagem_bytes = base64.b64decode(imagem_cod64)

                # Converte os bytes recebidos em uma imagem abrindo-os com o Pillow
                imagem = Image.open(io.BytesIO(imagem_bytes))

                # Redimensiona a imagem para a largura (x) e altura (y) informadas
                # O método resize espera uma tupla com (largura, altura)
                imagem_redimensionada = imagem.resize((var1, var2))

                # Salva a nova imagem com o tamanho alterado
                imagem_redimensionada.save(imagem_nome)
                resultado = "Imagem redimensionada"
                
            case _:
                resultado = "Invalido"


        with open("cache_em_disco_operacoes.txt", "a", encoding="utf-8") as f:
            expressao_final = f"{var1}{valores}{var2}:{resultado}\n"
            f.write(expressao_final)

        resultado_bytes = str(resultado).encode("utf-8")
        conexao.sendall(resultado_bytes)
    
    except Exception as e:
        print(f"Erro ao processar requisição(Operação 1): {e}")
        
    finally:
        # Fecha a conexão com este cliente específico, mas o loop continua aberto para o próximo
        conexao.close()