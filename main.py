from cliente import *
<<<<<<< HEAD

SERVIDOR_NOMEACAO_IP = "127.0.0.1"
SERVIDOR_NOMEACAO_PORTA = 5000


def obterProporcoes():
    entrada_proporcoes = input("Digite as proporções: X:Y: ")
    proporcoes_x_y = entrada_proporcoes.split(":")
    x = proporcoes_x_y[0]
    y = proporcoes_x_y[1]
    return x, y

'''
def meu_decorator(f):
    def resultado():
        print("Entrando...\n")
        f()
        print("Saindo...\n")
        
    return resultado

@meu_decorator
def funcao():
    print("Ola mundo!\n")

def main():
    funcao()
'''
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
=======
import config

HOST = config.IP_SERVIDOR
PORTA = config.PORTA

def main():
    calcula = CalculadoraRPC(HOST)
    print(calcula.produto(13, 3))

    calcula.Desligar()
>>>>>>> 6080645dcc1cbd6454de762eae198a91e12f756b

if __name__ == "__main__":
    main()