import pulp
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple


# 1. DOMÍNIO E DADOS (Single Responsibility)


@dataclass(frozen=True)
class Item:
    id: int

@dataclass(frozen=True)
class Pedido:
    id: int
    demandas: Dict[int, int]  # Map: item_id -> quantidade

    def total_itens(self) -> int:
        return sum(self.demandas.values())

    def quantidade_item(self, item_id: int) -> int:
        return self.demandas.get(item_id, 0)

@dataclass(frozen=True)
class Corredor:
    id: int
    estoque: Dict[int, int]  # Map: item_id -> quantidade

    def quantidade_disponivel(self, item_id: int) -> int:
        return self.estoque.get(item_id, 0)

@dataclass
class ContextoProblema:
    """Encapsula todos os dados do problema para injeção de dependência."""
    pedidos: List[Pedido]
    corredores: List[Corredor]
    itens_unicos: List[int]
    lb: int
    ub: int

@dataclass
class ResultadoWave:
    pedidos_selecionados: List[int]
    corredores_selecionados: List[int]
    total_itens: int
    num_corredores: int
    score: float


# 2. ABSTRAÇÃO DO SOLVER (Open/Closed Principle)


class ISolverStrategy(ABC):
    """Interface para estratégias de resolução."""
    @abstractmethod
    def resolver(self, contexto: ContextoProblema) -> Optional[ResultadoWave]:
        pass

# 3. IMPLEMENTAÇÃO DO SOLVER (MIP)


class MipIterativoSolver(ISolverStrategy):
    """
    Resolve o problema fracionário iterando sobre o denominador (número de corredores).
    Transforma o problema não-linear em múltiplos problemas lineares (MIP).
    """

    def resolver(self, ctx: ContextoProblema) -> Optional[ResultadoWave]:
        melhor_resultado: Optional[ResultadoWave] = None
        
        # Itera sobre cada possível número de corredores (k)
        # O problema se torna: Maximizar Itens sujeito a sum(Corredores) == k
        total_corredores = len(ctx.corredores)
        
        for k in range(1, total_corredores + 1):
            resultado_k = self._resolver_para_k_corredores(ctx, k)
            
            if resultado_k:
                if melhor_resultado is None or resultado_k.score > melhor_resultado.score:
                    melhor_resultado = resultado_k
        
        return melhor_resultado

    def _resolver_para_k_corredores(self, ctx: ContextoProblema, k: int) -> Optional[ResultadoWave]:
        # Criação do Problema de Maximização
        prob = pulp.LpProblem(f"Wave_Optimization_K_{k}", pulp.LpMaximize)

        # Variáveis de Decisão
        # x[o] = 1 se o pedido 'o' for selecionado, 0 caso contrário
        x = {p.id: pulp.LpVariable(f"x_pedido_{p.id}", cat=pulp.LpBinary) for p in ctx.pedidos}
        
        # y[a] = 1 se o corredor 'a' for selecionado, 0 caso contrário
        y = {c.id: pulp.LpVariable(f"y_corredor_{c.id}", cat=pulp.LpBinary) for c in ctx.corredores}

        # Função Objetivo (Linearizada para este sub-problema): Maximizar total de itens
        prob += pulp.lpSum([x[p.id] * p.total_itens() for p in ctx.pedidos])

        # --- Restrições ---

        # 1. Restrição Fixa de Corredores (Linearização da fração)
        prob += pulp.lpSum([y[c.id] for c in ctx.corredores]) == k

        # 2. Limites Operacionais (LB e UB) 
        total_itens_selecionados = pulp.lpSum([x[p.id] * p.total_itens() for p in ctx.pedidos])
        prob += total_itens_selecionados >= ctx.lb, "Lower_Bound"
        prob += total_itens_selecionados <= ctx.ub, "Upper_Bound"

        # 3. Restrição de Estoque (Inventory) 
        # Para cada item i, a demanda selecionada <= estoque selecionado
        for item_id in ctx.itens_unicos:
            demanda_total_item = pulp.lpSum([x[p.id] * p.quantidade_item(item_id) for p in ctx.pedidos])
            estoque_total_item = pulp.lpSum([y[c.id] * c.quantidade_disponivel(item_id) for c in ctx.corredores])
            prob += demanda_total_item <= estoque_total_item, f"Estoque_Item_{item_id}"

        # Resolver (sem exibir log do solver)
        status = prob.solve(pulp.PULP_CBC_CMD(msg=False))

        if status == pulp.LpStatusOptimal:
            # Recuperar valores
            pedidos_sel = [pid for pid, var in x.items() if var.value() > 0.5]
            corredores_sel = [cid for cid, var in y.items() if var.value() > 0.5]
            total_itens = sum([ctx.pedidos[pid].total_itens() for pid in range(len(ctx.pedidos)) if pid in pedidos_sel])
            
            # Calcular score (Função Objetivo Original)
            score = total_itens / k if k > 0 else 0
            
            return ResultadoWave(
                pedidos_selecionados=sorted(pedidos_sel),
                corredores_selecionados=sorted(corredores_sel),
                total_itens=int(total_itens),
                num_corredores=k,
                score=score
            )
        
        return None


# 4. ORQUESTRAÇÃO E APRESENTAÇÃO


class OtimizadorWave:
    """Fachada para utilizar o sistema de otimização."""
    def __init__(self, solver: ISolverStrategy):
        self.solver = solver

    def executar(self, dados: ContextoProblema):
        print(">>> Iniciando Otimização de Wave...")
        resultado = self.solver.resolver(dados)
        
        if resultado:
            print("\n=== Solução Ótima Encontrada ===")
            print(f"Pedidos Selecionados (Backlog): {resultado.pedidos_selecionados}")
            print(f"Corredores Selecionados: {resultado.corredores_selecionados}")
            print(f"Total de Itens: {resultado.total_itens}")
            print(f"Total de Corredores: {resultado.num_corredores}")
            print(f"Função Objetivo (Produtividade): {resultado.score:.2f} itens/corredor")
            return resultado
        else:
            print("Nenhuma solução viável encontrada dentro das restrições.")
            return None


# 5. EXECUÇÃO (Exemplo do PDF)


if __name__ == "__main__":
    # Dados extraídos da Tabela 1 e 2 do PDF [cite: 80, 83]
    
    # Tabela 1: Pedidos
    pedidos_data = [
        Pedido(0, {0: 3, 1: 0, 2: 1, 3: 0, 4: 0}), # Total 4 itens
        Pedido(1, {0: 0, 1: 1, 2: 0, 3: 1, 4: 0}), # Total 2 itens
        Pedido(2, {0: 0, 1: 0, 2: 0, 3: 1, 4: 2}), # Total 3 itens
        Pedido(3, {0: 1, 1: 0, 2: 1, 3: 2, 4: 1}), # Total 5 itens
        Pedido(4, {0: 0, 1: 0, 2: 0, 3: 1, 4: 0})  # Total 1 item
    ]
    
    # Tabela 2: Corredores
    corredores_data = [
        Corredor(0, {0: 2, 1: 1, 2: 1, 3: 0, 4: 1}),
        Corredor(1, {0: 2, 1: 2, 2: 1, 3: 0, 4: 1}),
        Corredor(2, {0: 0, 1: 0, 2: 2, 3: 1, 4: 2}),
        Corredor(3, {0: 0, 1: 1, 2: 2, 3: 1, 4: 1}),
        Corredor(4, {0: 0, 1: 2, 2: 1, 3: 1, 4: 2})
    ]
    
    todos_itens = [0, 1, 2, 3, 4]
    
    # Configuração do problema (LB=5, UB=12) [cite: 79]
    contexto = ContextoProblema(
        pedidos=pedidos_data,
        corredores=corredores_data,
        itens_unicos=todos_itens,
        lb=5,
        ub=12
    )
    
    # Injeção de Dependência: Escolha da estratégia de solver
    solver_strategy = MipIterativoSolver()
    app = OtimizadorWave(solver_strategy)
    
    app.executar(contexto)