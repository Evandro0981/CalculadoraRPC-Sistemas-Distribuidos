from cliente import *

SERVIDOR_NOMEACAO_IP = "127.0.0.1"
SERVIDOR_NOMEACAO_PORTA = 5000


def main():
    calcula = CalculadoraRPC(SERVIDOR_NOMEACAO_IP, SERVIDOR_NOMEACAO_PORTA)
    print("Digite 0 para sair...\n\n")
    while True:
        resposta = input("Escreva a operação desejada -> x*y, x+y, x-y, x+y:")        
        if resposta == "0":
            break
        resultado = calcula.realizar_operacao(resposta)
        if resultado != -1:
            print(f"Resposta: {resultado}")
        else:
            print("Operação invalida!\n")

    #Limpa o arquivo quando o programa finaliza
    with open("cache_em_disco_operacoes.txt", "w") as limpar:
        pass

    '''
    calcula.redimencionar_imagem("imagem.jpg", "nova_imagem.jpg", x, y)
    '''

if __name__ == "__main__":
    main()