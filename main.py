from cliente import *
import config

HOST = config.IP_SERVIDOR
PORTA = config.PORTA

def main():
    calcula = CalculadoraRPC(HOST)
    print(calcula.produto(13, 3))

    calcula.Desligar()

if __name__ == "__main__":
    main()