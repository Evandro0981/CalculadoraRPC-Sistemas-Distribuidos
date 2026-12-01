# Calculadora RPC — Sistemas Distribuídos

Projeto desenvolvido para a disciplina de **Sistemas Distribuídos**, implementando uma calculadora distribuída baseada na arquitetura **Cliente-Servidor com Servidor de Nomeação** via sockets TCP, cache em memória no cliente, cache circular em disco nos servidores e interface gráfica.

> **Nota sobre o uso de IA:** A arquitetura distribuída, a comunicação via sockets, o servidor de nomeação, os servidores de operações e a lógica de cache foram desenvolvidos no contexto da disciplina. O uso de Inteligência Artificial foi empregado principalmente na criação da interface gráfica (`Executar.py`) e em ajustes pontuais de integração.

---

## Arquitetura do Projeto

O sistema é composto por um **Cliente**, um **Servidor de Nomeação** e três **Servidores de Operações** replicados:

1. **Cliente (`Cliente e historico/cliente.py` / `Cliente e historico/main.py` / `Executar.py`)**
   - Recebe a operação desejada e consulta o Servidor de Nomeação para descobrir qual servidor de operações atenderá à requisição.
   - Mantém um **cache em memória temporário** com tempo de expiração (`LIMITE_CACHE = 10` segundos) para evitar chamadas repetidas em curto intervalo.

2. **Servidor de Nomeação (`Servidores de Operações/servidorNomeacao.py`)**
   - Escuta na porta `5000` (`127.0.0.1:5000`).
   - Recebe o tipo de operação (`+`, `-`, `*`, `/`, `%` ou `redimensionar`) e sorteia (`random.choice`) um dos servidores de operação disponíveis (`5100`, `5200` ou `5300`), retornando `IP:PORTA` ao cliente.

3. **Servidores de Operações (`Servidores de Operações/servidorOperacoes-1.py`, `Servidores de Operações/servidorOperacoes-2.py`, `Servidores de Operações/servidorOperacoes-3.py`)**
   - Escutam nas portas `5100`, `5200` e `5300`, respectivamente.
   - Executam as operações matemáticas e o redimensionamento de imagens (`Pillow`).
   - Utilizam um **cache em disco circular (`Cliente e historico/cache_em_disco.txt`)** com limite máximo de **125 bytes**:
     - Enquanto o arquivo tiver menos de 125 bytes, novas operações são adicionadas ao final.
     - Ao atingir 125 bytes, o índice de escrita retorna ao início do arquivo (`linha 0`) e passa a sobrescrever sequencialmente as operações antigas já armazenadas.

---

## Funcionalidades

### 1. Operações Simples (CLI e Interface Gráfica)
- Suporta expressões no formato `x+y`, `x-y`, `x*y`, `x/y` e `x%y`.
- Disponível via terminal (`Cliente e historico/main.py`) e pela janela **Operações simples** em `Executar.py`, que também exibe o histórico da sessão.

### 2. Pegar Notícia UOL (`Executar.py`)
- Acessa a página inicial do UOL (`https://www.uol.com.br/`) utilizando `requests` e `html.parser`.
- Extrai as **5 primeiras notícias** disponíveis e mede com `time.perf_counter()` o tempo total gasto na operação.

### 3. Redimensionar Imagem (`Cliente e historico/cliente.py`, `Servidores de Operações/servidorOperacoes-*.py`, `Executar.py`)
- Abre uma janela dedicada para informar as proporções desejadas (**Largura X** e **Altura Y** em pixels).
- Codifica a imagem em Base64, envia via JSON para o servidor sorteado pelo Servidor de Nomeação, redimensiona usando `Pillow` e salva o resultado na pasta `imagens/` (padrão: `imagens/imagem.jpg` → `imagens/imagemRedimencionada.jpg`).

---

## Estrutura de Arquivos

- `Executar.py` — Interface gráfica (GTK 3 / PyGObject) com as opções **Operações simples**, **Pegar notícia UOL** e **Redimensionar imagem**.
- `Cliente e historico/main.py` — Interface em linha de comando (CLI) para executar operações simples.
- `Cliente e historico/cliente.py` — Classe `CalculadoraRPC` com comunicação via sockets, cache em memória no cliente e envio de imagens.
- `Cliente e historico/cache_em_disco.txt` — Arquivo de cache em disco com limite circular de 125 bytes.
- `Servidores de Operações/servidorNomeacao.py` — Servidor de nomeação que distribui requisições entre os servidores de operações.
- `Servidores de Operações/servidorOperacoes-1.py` — Servidor de operações na porta `5100`.
- `Servidores de Operações/servidorOperacoes-2.py` — Servidor de operações na porta `5200`.
- `Servidores de Operações/servidorOperacoes-3.py` — Servidor de operações na porta `5300`.
- `imagens/imagem.jpg` — Imagem de exemplo utilizada no redimensionamento (as novas imagens redimensionadas são salvas nesta mesma pasta).
- `Arquivo de Configuração/config.py` — Arquivo com constantes da primeira versão simples da calculadora.

---

## Pré-requisitos

- **Python 3.10+** (utiliza `match/case`)
- **Pillow** (`PIL`)
- **Requests** (`requests`)
- **PyGObject / GTK 3** (`gi`) — necessário para executar `Executar.py`

Instalação das bibliotecas Python (caso necessário):
```bash
pip install pillow requests PyGObject
```

---

## Como Executar

Abra terminais separados na pasta raiz do projeto e inicie primeiro o Servidor de Nomeação e os Servidores de Operações:

```bash
# Terminal 1 - Servidor de Nomeação
python3 "Servidores de Operações/servidorNomeacao.py"

# Terminal 2 - Servidor de Operações 1
python3 "Servidores de Operações/servidorOperacoes-1.py"

# Terminal 3 - Servidor de Operações 2
python3 "Servidores de Operações/servidorOperacoes-2.py"

# Terminal 4 - Servidor de Operações 3
python3 "Servidores de Operações/servidorOperacoes-3.py"
```

Em seguida, inicie o cliente pela **interface gráfica**:
```bash
python3 Executar.py
```

Ou pelo **terminal (CLI)**:
```bash
python3 "Cliente e historico/main.py"
```
