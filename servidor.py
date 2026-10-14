import socket
import json
import config

SERVIDOR = config.IP_CLIENTE
PORTA = config.PORTA

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind((SERVIDOR, PORTA))
servidor.listen(1)

conexao, endereco = servidor.accept()

#Recebe os bytes da lista.
dados = conexao.recv(1024)
#Decodifica os dados
operacao_valores = json.loads(dados.decode("utf-8"))
resultado=0

match operacao_valores[0]:
    case config.SOMA:
        resultado = operacao_valores[1] + operacao_valores[2]
    case config.SUBTRAIR:
        resultado = operacao_valores[1] - operacao_valores[2]
    case config.DIVISAO_RESTO:
        resultado = operacao_valores[1] % operacao_valores[2]
    case config.DIVISAO_PRODUTO:
        resultado = operacao_valores[1] / operacao_valores[2]
    case _:
        resultado = "Invalido"

resultado_bytes = json.dumps(resultado).encode("utf-8")
conexao.sendall(resultado_bytes)