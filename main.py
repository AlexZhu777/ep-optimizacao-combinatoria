import pandas as pd
from ortools.sat.python import cp_model
import io

print("Iniciando o processo de otimização\n")
print("-------------------------------------------------------\n")

# --- Carregar os Dados do CSV ---
try:
    # Carregue o arquivo
    df = pd.read_csv("dados.csv")
    print(f"Dados originais: {len(df)} linhas (cilindros).")

    df_clean = df.copy()

    print(f"Dados a serem usados: {len(df_clean)} linhas (cilindros).")

    # Resetar o index para garantir que os índices sejam de 0 a N-1
    df_clean = df_clean.reset_index(drop=True)

except FileNotFoundError:
    print("Erro: O arquivo 'dados.csv' não foi encontrado.")
    exit()
except Exception as e:
    print(f"Erro ao ler o CSV: {e}")
    exit()

# --- Preparar Dados para o Modelo de Otimização ---

# Tratar volumes com decimais: multiplicar por 100 para usar inteiros
df_clean['Volume_Int'] = (
    df_clean['Volume do cilindro (mL)'] * 100).round().astype(int)

# Alvos do problema
TARGET_CONTEINERES = 35
TARGET_VOLUME_INT = 516369  # (5163.69 * 100)
TARGET_PESO = 18844

# Mapeamento para o modelo
df_clean['Cont_ID'] = df_clean['Contêiner'].astype('category').cat.codes
df_clean['Caixa_ID'] = (df_clean['Contêiner'] + '_' +
                        df_clean['Caixa']).astype('category').cat.codes

# Dicionários de mapeamento
map_caixa_para_cont = dict(zip(df_clean['Caixa_ID'], df_clean['Cont_ID']))
map_cilindro_para_caixa = dict(zip(df_clean.index, df_clean['Caixa_ID']))

# Número de cilindros, caixas e contêineres únicos
num_cilindros = len(df_clean)
num_caixas = df_clean['Caixa_ID'].nunique()
num_conteineres = df_clean['Cont_ID'].nunique()

# Listas de "filhos" para cada "pai"
cilindros_por_caixa = df_clean.groupby('Caixa_ID').apply(
    lambda x: list(x.index), include_groups=False).to_dict()
caixas_por_conteiner = df_clean.groupby(
    'Cont_ID')['Caixa_ID'].unique().apply(list).to_dict()

# Garantir que todos os IDs estejam presentes nos dicionários
all_caixa_ids = set(df_clean['Caixa_ID'].unique())
all_cont_ids = set(df_clean['Cont_ID'].unique())

for i in all_caixa_ids:
    if i not in cilindros_por_caixa:
        cilindros_por_caixa[i] = []
for i in all_cont_ids:
    if i not in caixas_por_conteiner:
        caixas_por_conteiner[i] = []


print("--- Formulação do Modelo ---")
model = cp_model.CpModel()

# Variáveis de Decisão
x = [model.NewBoolVar(f'cilindro_{i}') for i in range(num_cilindros)]
y = [model.NewBoolVar(f'caixa_{j}') for j in range(num_caixas)]
z = [model.NewBoolVar(f'conteiner_{k}') for k in range(num_conteineres)]

# Mapear os IDs de categoria para os índices das variáveis
map_caixa_id_to_var_index = {caixa_id: i for i,
                             caixa_id in enumerate(all_caixa_ids)}
map_cont_id_to_var_index = {cont_id: i for i,
                            cont_id in enumerate(all_cont_ids)}


# --- Restrições de Hierarquia (a-d) ---
for i in range(num_cilindros):
    caixa_id = map_cilindro_para_caixa[i]
    caixa_var_index = map_caixa_id_to_var_index[caixa_id]
    model.Add(x[i] <= y[caixa_var_index])

for caixa_id, cont_id in map_caixa_para_cont.items():
    caixa_var_index = map_caixa_id_to_var_index[caixa_id]
    cont_var_index = map_cont_id_to_var_index[cont_id]
    model.Add(y[caixa_var_index] <= z[cont_var_index])

for cont_id, lista_caixa_ids in caixas_por_conteiner.items():
    cont_var_index = map_cont_id_to_var_index[cont_id]
    if lista_caixa_ids:
        vars_caixas_filhas = [y[map_caixa_id_to_var_index[caixa_id]]
                              for caixa_id in lista_caixa_ids]
        model.AddMaxEquality(z[cont_var_index], vars_caixas_filhas)
    else:
        model.Add(z[cont_var_index] == 0)

for caixa_id, lista_cilindro_indices in cilindros_por_caixa.items():
    caixa_var_index = map_caixa_id_to_var_index[caixa_id]
    if lista_cilindro_indices:
        vars_cilindros_filhos = [x[i] for i in lista_cilindro_indices]
        model.AddMaxEquality(y[caixa_var_index], vars_cilindros_filhos)
    else:
        model.Add(y[caixa_var_index] == 0)

# --- Restrições do Problema ---

# (e) Exatamente 35 contêineres selecionados
model.Add(sum(z) == TARGET_CONTEINERES)

# (g) Peso total exatamente 18.844 g
pesos_list = df_clean['Peso do cilindro (g)'].tolist()
model.Add(sum(x[i] * pesos_list[i]
          for i in range(num_cilindros)) == TARGET_PESO)

# (f) Volume total exatamente 5163.69 mL (usando inteiros)
volumes_int_list = df_clean['Volume_Int'].tolist()
model.Add(sum(x[i] * volumes_int_list[i]
          for i in range(num_cilindros)) == TARGET_VOLUME_INT)


print("Modelo formulado. Iniciando o solver...")

# --- Resolver ---
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 30.0

status = solver.Solve(model)

# --- Apresentar Resultados ---
if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    print("--- SOLUÇÃO ENCONTRADA ---")

    indices_selecionados = [i for i in range(
        num_cilindros) if solver.Value(x[i]) == 1]
    df_solucao = df_clean.iloc[indices_selecionados].copy()

    print(f"\nTotal de {len(df_solucao)} cilindros selecionados.\n")

    print("--- Verificação das Restrições ---")
    cont_unicos = df_solucao['Contêiner'].nunique()
    peso_total = df_solucao['Peso do cilindro (g)'].sum()
    volume_total = df_solucao['Volume do cilindro (mL)'].sum()

    print(
        f"Contêineres selecionados: {cont_unicos} (Alvo: {TARGET_CONTEINERES})")
    print(f"Peso total: {peso_total} (Alvo: {TARGET_PESO})")
    print(f"Volume total: {volume_total:.2f} (Alvo: 5163.69)")

    print("\n--- Lista de Cilindros Selecionados ---")
    print("(Contêiner, Caixa, Cilindro, Peso, Volume)")

    print(df_solucao[['Contêiner', 'Caixa', 'Cilindro',
          'Peso do cilindro (g)', 'Volume do cilindro (mL)']])

elif status == cp_model.INFEASIBLE:
    print("--- NENHUMA SOLUÇÃO ENCONTRADA ---")
else:
    print(f"O solver parou com o status: {status}")

# --- SALVAR O ARQUIVO CSV ---
colunas_finais = ['Contêiner', 'Caixa', 'Cilindro',
                  'Peso do cilindro (g)', 'Volume do cilindro (mL)']

# Recria o df_solucao SÓ com as colunas originais (para garantir)
df_solucao_final = df_clean.iloc[indices_selecionados][colunas_finais].copy()

df_solucao_final.to_csv("solucao.csv", index=False)

print("\n--- Arquivo com os resultados salvo ---")
