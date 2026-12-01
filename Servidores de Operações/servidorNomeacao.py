import socket
import random

SERVIDOR = "127.0.0.1"
PORTA = 5000

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind((SERVIDOR, PORTA))
servidor.listen(5)  # Aumentei a fila de espera para aceitar mais conexões

print("\nRodando o servidor de nomeação...\n")

dicionarioPortas = {
    "+": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"],
    "-": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"],
    "/": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"],
    "%": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"],
    "*": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"],
    "redimensionar": ["127.0.0.1:5100", "127.0.0.1:5200", "127.0.0.1:5300"]
}

# Loop infinito para manter o servidor rodando e atendendo várias vezes
while True:
    # Fica em espera bloqueante até que um cliente se conecte
    conexao, endereco = servidor.accept()
    
    try:
        # Recebe os dados da operação solicitada
        dados_decodificados = conexao.recv(1024).decode("utf-8")
        
        if not dados_decodificados:
            conexao.close()
            continue

        # Sorteia a porta com base no dicionário
        item_sorteado = random.choice(dicionarioPortas[dados_decodificados])
        print(f"Requisição recebida de {endereco} para '{dados_decodificados}' -> Sorteado: {item_sorteado}")
        
        # Envia de volta para o cliente
        resultado_bytes = item_sorteado.encode("utf-8")
        conexao.sendall(resultado_bytes)
        
    except Exception as e:
        print(f"Erro ao processar requisição(Nomeação): {e}")
        
    finally:
        # Fecha a conexão com este cliente específico, mas o loop continua aberto para o próximo
        conexao.close()