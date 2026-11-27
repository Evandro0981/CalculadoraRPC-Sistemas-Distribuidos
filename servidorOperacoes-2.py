import socket
import json
import base64
import io

from PIL import Image

RECEPITOR = "127.0.0.1"
PORTA = 5200

#Obtem os dados do dicionario.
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

print("\nRodando o servidor 2\n")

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
            case "soma":
                print("\nRodou soma\n")
                resultado = var1 + var2
            case "subtracao":
                print("\nRodou sutracao\n")
                resultado = var1 - var2
            case "resto":
                print("\nRodou divisao por resto\n")
                resultado = var1 % var2
            case "produto":
                print("\nRodou divisao por produto\n")
                resultado = var1 / var2
            case "multiplicacao":
                print("\nRodou multiplicacao \n")
                resultado = var1 * var2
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

        resultado_bytes = str(resultado).encode("utf-8")
        conexao.sendall(resultado_bytes)
    
    except Exception as e:
        print(f"Erro ao processar requisição(Operação 2): {e}")
        
    finally:
        # Fecha a conexão com este cliente específico, mas o loop continua aberto para o próximo
        conexao.close()