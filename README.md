# Desafio de Otimização SBPO 2025 - Coleta de Pedidos em Waves

[cite_start]Este repositório contém a solução computacional para o **Problema da Seleção de Pedidos Ótima** proposto no desafio SBPO 2025 / Mercado Livre.

A solução foi desenvolvida em **Python 3**, utilizando a biblioteca **PuLP** para modelagem matemática e seguindo princípios de design de software **SOLID** e Orientação a Objetos.

---

## 📋 Descrição do Problema

O objetivo é otimizar o processo de *picking* (coleta) em um armazém. [cite_start]Deve-se selecionar um subconjunto de pedidos (uma *Wave*) e um subconjunto de corredores para maximizar a produtividade[cite: 19, 56].

### Função Objetivo
[cite_start]A métrica de produtividade é definida pela razão entre o total de itens coletados e o número de corredores visitados[cite: 60]:

$$\text{Maximizar } Z = \frac{\sum_{o \in O'} \sum_{i \in I_o} u_{oi}}{|A'|}$$

Onde:
* [cite_start]$O'$ é o subconjunto de pedidos selecionados (Wave)[cite: 59].
* [cite_start]$A'$ é o subconjunto de corredores visitados[cite: 59].
* [cite_start]$u_{oi}$ é a quantidade do item $i$ no pedido $o$[cite: 51].

### Restrições
O algoritmo respeita as seguintes restrições operacionais:
1.  [cite_start]**Limites da Wave (LB/UB):** O total de itens deve estar entre um limite inferior e superior definidos ($LB \le \text{Total} \le UB$)[cite: 64].
2.  [cite_start]**Disponibilidade de Estoque:** A demanda total de um item na wave não pode exceder o estoque disponível nos corredores selecionados ($\sum \text{Demanda} \le \sum \text{Estoque}$)[cite: 71].

---

## 🚀 Estratégia de Solução

O problema original é **Não-Linear** devido à divisão na função objetivo (número de itens / número de corredores). Para garantir a otimalidade global sem recorrer a heurísticas aproximadas, adotou-se uma estratégia de **Linearização Iterativa**:

1.  Como o número de corredores ($|A'|$) é um inteiro discreto e finito, iteramos sobre todos os tamanhos possíveis de subconjuntos de corredores ($k = 1, \dots, |A|$).
2.  Para cada $k$ fixo, o problema torna-se um **MIP (Mixed Integer Programming)** linear:
    * *Maximizar:* Total de Itens.
    * *Sujeito a:* $\sum \text{Corredores} = k$ (e demais restrições de estoque/capacidade).
3.  O solver resolve cada sub-problema e a solução com a melhor razão (Itens/$k$) é retornada.

---

## 🛠️ Tecnologias e Arquitetura

* **Linguagem:** Python 3.10+
* **Solver:** PuLP (CBC Solver padrão)
* **Design:**
    * **Single Responsibility Principle (SRP):** Classes distintas para Definição de Dados (`Pedido`, `Corredor`), Estratégia de Resolução (`ISolverStrategy`) e Orquestração (`OtimizadorWave`).
    * **Open/Closed Principle (OCP):** A interface `ISolverStrategy` permite adicionar novos algoritmos (ex: Meta-heurísticas) sem alterar o código principal.

---

## 📦 Instalação e Execução

### Pré-requisitos
* Python 3.x
* Git

### Configuração do Ambiente
```bash
# 1. Clone o repositório
git clone [https://github.com/seu-usuario/desafio-sbpo-2025.git](https://github.com/seu-usuario/desafio-sbpo-2025.git)
cd desafio-sbpo-2025

# 2. Crie um ambiente virtual (Recomendado)
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# 3. Instale as dependências
pip install pulp