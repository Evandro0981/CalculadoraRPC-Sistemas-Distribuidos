import socket
import json
import config

class CalculadoraRPC:
    def __init__(self, host):
        '''
            Estabelece uma conexão com o servidor.
        '''
        self.cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.cliente.connect((host, config.PORTA))
        self.x=0
        self.y=0
    
    def Desligar(self):
        '''
            Fecha a conexão com o servidor.
        '''
        self.cliente.close()

    def soma(self, x:float, y:float):
        '''
            Operação de adição.
        '''
        self.x = x
        self.y = y
        return self.__enviarCalculo(config.SOMA)

    def subtracao(self, x:float, y:float):
        '''
            Operação de subtração.
        '''
        self.x = x
        self.y = y
        return self.__enviarCalculo(config.SUBTRAIR)
        
    def produto(self, x:float, y:float):
        '''
            Operação de divisão, retornando seu produto.
        '''
        self.x = x
        self.y = y
        return self.__enviarCalculo(config.DIVISAO_PRODUTO)
    
    def divisao(self, x:float, y:float):
        '''
            Operação de divisão, retornando o resto.
        '''
        self.x = x
        self.y = y
        return self.__enviarCalculo(config.DIVISAO_RESTO)
    
    def __enviarCalculo(self, operacao):
        #Conjunto de bytes prontos para envio.
        bytes_Operacoes = json.dumps([operacao, self.x, self.y]).encode("utf-8")

        #Envia os bytes
        self.cliente.sendall(bytes_Operacoes)

        #Recebe o resultado
        dados = self.cliente.recv(1024).decode("utf-8")
        return json.loads(dados)