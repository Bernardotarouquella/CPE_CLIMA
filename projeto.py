import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ===============================================================
# PARTE 1 - LEITURA DO ARQUIVO E CÁLCULOS (sem interface)
# ===============================================================
def ler_dados(caminho):
    """Lê o CSV, ignorando as linhas de metadados do topo."""
    with open(caminho, encoding="utf-8") as f:
        linhas = f.read().splitlines()

    # a linha de cabeçalho dos dados começa com "time"
    inicio = None
    for i, linha in enumerate(linhas):
        if linha.startswith("time"):
            inicio = i
            break
    if inicio is None:
        raise ValueError("Coluna 'time' não encontrada.")

    df = pd.read_csv(caminho, skiprows=inicio)

    # tira a unidade do nome: "temperature_2m_max (°C)" -> "temperature_2m_max"
    df.columns = [c.split(" (")[0] for c in df.columns]
    df["time"] = pd.to_datetime(df["time"])

    # horários em horas decimais (06:30 -> 6.5)
    nascer = pd.to_datetime(df["sunrise"])
    por = pd.to_datetime(df["sunset"])
    df["nascer"] = nascer.dt.hour + nascer.dt.minute / 60
    df["por"] = por.dt.hour + por.dt.minute / 60
    df["tempo_luz"] = df["daylight_duration"] / 3600   # segundos -> horas
    return df


def data_br(data):
    return data.strftime("%d/%m/%Y")


def hora(h):
    """6.5 -> '06:30'"""
    minutos = round(h * 60)
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def numero(v, casas=1):
    return f"{v:.{casas}f}".replace(".", ",")


# Cada função recebe os dados do período e devolve:
#   tabela -> lista de (indicador, valor)
#   series -> lista de (nome, valores, cor)   [usadas no gráfico]
def temperatura(d):
    dia_max = d.loc[d["temperature_2m_max"].idxmax()]
    dia_min = d.loc[d["temperature_2m_min"].idxmin()]
    tabela = [
        ("Máxima Período", numero(d["temperature_2m_max"].max()) + " °C"),
        ("Mínima Período", numero(d["temperature_2m_min"].min()) + " °C"),
        ("Média Período", numero(d["temperature_2m_mean"].mean()) + " °C"),
        ("Dia de Maior Máxima", data_br(dia_max["time"]) + " (" + numero(dia_max["temperature_2m_max"]) + " °C)"),
        ("Dia de Menor Mínima", data_br(dia_min["time"]) + " (" + numero(dia_min["temperature_2m_min"]) + " °C)"),
    ]
    series = [
        ("Máxima (°C)", d["temperature_2m_max"], "red"),
        ("Mínima (°C)", d["temperature_2m_min"], "blue"),
        ("Média (°C)", d["temperature_2m_mean"], "orange"),
    ]
    return tabela, series

def maior_sequencia_sem_chuva(d):
    maior = 0            # maior sequência encontrada até agora
    atual = 0            # tamanho da sequência que está em andamento
    inicio_atual = None  # data em que a sequência atual começou
    melhor_inicio = None
    melhor_fim = None

    for data, chuva in zip(d["time"], d["precipitation_sum"]):
        if chuva == 0:                    # dia seco
            if atual == 0:
                inicio_atual = data       # começou uma sequência nova
            atual += 1
            if atual > maior:             # bateu o recorde
                maior = atual
                melhor_inicio = inicio_atual
                melhor_fim = data
        else:                             # choveu: a sequência acaba
            atual = 0

    return maior, melhor_inicio, melhor_fim


def precipitacao(d):
    dia_max = d.loc[d["precipitation_sum"].idxmax()]
    sem_chuva = (d["precipitation_sum"] == 0).sum()
    maior, ini, fim = maior_sequencia_sem_chuva(d)
    if maior > 0:
        texto_seq = str(maior) + " dias (" + data_br(ini) + " a " + data_br(fim) + ")"
    else:
        texto_seq = "Nenhum dia sem chuva"
    tabela = [
        ("Soma Precipitação Período", numero(d["precipitation_sum"].sum()) + " mm"),
        ("Dia Maior Precipitação", data_br(dia_max["time"]) + " (" + numero(dia_max["precipitation_sum"]) + " mm)"),
        ("Dias Sem Precipitação", str(sem_chuva) + " dias"),
        ("Maior Sequência Sem Chuva", texto_seq),
    ]
    series = [
        ("Soma Precipitação (mm)", d["precipitation_sum"], "blue"),
        ("Horas Precipitação (h)", d["precipitation_hours"], "orange"),
    ]
    return tabela, series


def luz_dia(d):
    dia_max = d.loc[d["tempo_luz"].idxmax()]
    dia_min = d.loc[d["tempo_luz"].idxmin()]
    tabela = [
        ("Média Nascer", hora(d["nascer"].mean())),
        ("Média Pôr", hora(d["por"].mean())),
        ("Média Tempo Luz", hora(d["tempo_luz"].mean()) + " h"),
        ("Maior Tempo de Luz", data_br(dia_max["time"]) + " (" + hora(dia_max["tempo_luz"]) + " h)"),
        ("Menor Tempo Luz", data_br(dia_min["time"]) + " (" + hora(dia_min["tempo_luz"]) + " h)"),
    ]
    series = [
        ("Nascer", d["nascer"], "orange"),
        ("Pôr", d["por"], "purple"),
        ("Tempo de Luz", d["tempo_luz"], "green"),
    ]
    return tabela, series


def umidade(d):
    dia_max = d.loc[d["relative_humidity_2m_max"].idxmax()]
    dia_min = d.loc[d["relative_humidity_2m_min"].idxmin()]
    abaixo_30 = (d["relative_humidity_2m_min"] < 30).sum()
    tabela = [
        ("Média Máxima", numero(d["relative_humidity_2m_max"].mean()) + " %"),
        ("Média Mínima", numero(d["relative_humidity_2m_min"].mean()) + " %"),
        ("Média Período", numero(d["relative_humidity_2m_mean"].mean()) + " %"),
        ("Dia Máxima", data_br(dia_max["time"]) + " (" + numero(dia_max["relative_humidity_2m_max"], 0) + " %)"),
        ("Dia Mínima", data_br(dia_min["time"]) + " (" + numero(dia_min["relative_humidity_2m_min"], 0) + " %)"),
        ("Número de dias abaixo da mínima de 30%", str(abaixo_30) + " dias"),
    ]
    series = [
        ("Máxima (%)", d["relative_humidity_2m_max"], "blue"),
        ("Mínima (%)", d["relative_humidity_2m_min"], "red"),
        ("Média (%)", d["relative_humidity_2m_mean"], "green"),
    ]
    return tabela, series


# nome na tela -> (função de cálculo, colunas usadas para descartar dias sem dados)
PARAMETROS = {
    "Temperatura": (temperatura,
                    ["temperature_2m_max", "temperature_2m_min", "temperature_2m_mean"]),
    "Precipitação": (precipitacao,
                     ["precipitation_sum", "precipitation_hours"]),
    "Luz Dia": (luz_dia, ["nascer", "por", "tempo_luz"]),
    "Umidade Relativa": (umidade,
                         ["relative_humidity_2m_max", "relative_humidity_2m_min",
                          "relative_humidity_2m_mean"]),
}


def desenhar_grafico(fig, nome_param, datas, series):
    """Desenha o gráfico do período dentro da figura 'fig'."""
    fig.clear()
    ax = fig.add_subplot(111)
    ax.set_title(nome_param)
    ax.grid(alpha=0.3)

    if nome_param == "Precipitação":
        # soma em barras (eixo esquerdo) e horas em linha (eixo direito)
        nome, valores, cor = series[0]
        ax.bar(datas, valores, color=cor, width=1.0, label=nome)
        ax.set_ylabel(nome)
        ax2 = ax.twinx()
        nome2, valores2, cor2 = series[1]
        ax2.plot(datas, valores2, color=cor2, linewidth=0.8, alpha=0.6, label=nome2)
        # deixa as barras na frente da linha
        ax.set_zorder(ax2.get_zorder() + 1)
        ax.patch.set_visible(False)
        ax2.set_ylabel(nome2)
        # junta as legendas dos dois eixos
        itens = [ax.patches[0], ax2.lines[0]] if ax.patches else []
        ax.legend(itens, [nome, nome2], loc="upper left")
    else:
        for nome, valores, cor in series:
            ax.plot(datas, valores, color=cor, linewidth=1, label=nome)
        ax.legend(loc="best")
        if nome_param == "Luz Dia":
            # eixo vertical em HH:MM
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: hora(v)))
        else:
            ax.set_ylabel(nome_param)

    fig.autofmt_xdate()
    fig.tight_layout()


# ===============================================================
# PARTE 2 - INTERFACE (janelas)
# ===============================================================
class App(tk.Tk):                # Criação do app que herda tk.Tk, a janela principal
    def __init__(self):
        super().__init__()       #Inicializa a janela do Tkinter
        self.title("Análise Climática")   
        self.geometry("900x620")
        self.df = None            # dados carregados do CSV
        self.mostrando = "tabela"  # "tabela" ou "grafico"

        self.tela1 = self.criar_tela1()
        self.tela2 = self.criar_tela2()
        self.tela1.pack(fill="both", expand=True)

    # ---------------- TELA 1: escolher o arquivo ----------------
    def criar_tela1(self):
        tela = ttk.Frame(self, padding=40)       # cria um frame com espaçamento interno de 40 pixels
        ttk.Label(tela, text="Análise Climática", font=("Arial", 22, "bold")).pack(pady=10)
        ttk.Label(tela, text="Passo 1: escolha o arquivo CSV", font=("Arial", 13)).pack(pady=10)
        ttk.Button(tela, text="Escolher arquivo...", command=self.escolher_arquivo).pack(pady=10)
        return tela

    def escolher_arquivo(self):
        caminho = filedialog.askopenfilename(     # Pega o endreço do arquivo CSV escolhido pelo usuário
            title="Escolha o arquivo CSV",        
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")])     # filtro para mostrar apenas arquivos CSV
        if not caminho:
            return
        try:
            self.df = ler_dados(caminho)
        except Exception as erro:
            messagebox.showerror("Erro", "Não foi possível ler o arquivo.\n\n" + str(erro))
            return

        # preenche as datas com o período completo do arquivo
        self.ed_inicio.delete(0, tk.END)
        self.ed_inicio.insert(0, data_br(self.df["time"].min()))
        self.ed_fim.delete(0, tk.END)
        self.ed_fim.insert(0, data_br(self.df["time"].max()))

        self.tela1.pack_forget()
        self.tela2.pack(fill="both", expand=True)

    # ---------------- TELA 2: período, parâmetro e resultados ----------------
    def criar_tela2(self):
        tela = ttk.Frame(self, padding=10)        # cria um frame com espaçamento interno de 10 pixels

        # --- linha de cima: formulário ---
        form = ttk.Frame(tela)                    # cria um frame para o formulário
        form.pack(fill="x")

        ttk.Label(form, text="Data inicial:").pack(side="left")
        self.ed_inicio = ttk.Entry(form, width=11)               # cria o campoe de texto
        self.ed_inicio.pack(side="left", padx=5)

        ttk.Label(form, text="Data final:").pack(side="left")
        self.ed_fim = ttk.Entry(form, width=11)
        self.ed_fim.pack(side="left", padx=5)

        ttk.Label(form, text="Parâmetro:").pack(side="left")
        self.cb_param = ttk.Combobox(form, values=list(PARAMETROS), state="readonly", width=18)      # cria a caixa de seleção com os parâmetros disponíveis
        self.cb_param.current(0)
        self.cb_param.pack(side="left", padx=5)

        ttk.Button(form, text="Analisar", command=self.analisar).pack(side="left", padx=5)
        ttk.Button(form, text="Trocar arquivo", command=self.trocar_arquivo).pack(side="right")
        ttk.Label(tela, text="(datas no formato dd/mm/aaaa)").pack(anchor="w")

        # --- barra com as setas ---
        barra = ttk.Frame(tela)
        barra.pack(fill="x", pady=8)
        ttk.Button(barra, text="◀", width=4, command=self.alternar).pack(side="left")
        self.lb_titulo = ttk.Label(barra, text="", font=("Arial", 13, "bold"), anchor="center")
        self.lb_titulo.pack(side="left", expand=True, fill="x")
        ttk.Button(barra, text="▶", width=4, command=self.alternar).pack(side="right")

        # --- área de resultados: tabela e gráfico (um por vez) ---
        self.area = ttk.Frame(tela)
        self.area.pack(fill="both", expand=True)

        self.quadro_tabela = ttk.Frame(self.area)
        self.tabela = ttk.Treeview(self.quadro_tabela, columns=("indicador", "valor"),    #Criação da tabela
                                   show="headings", height=8)                         # Mostra o cabeçalho das colunas e dados
        self.tabela.heading("indicador", text="Indicador")
        self.tabela.heading("valor", text="Valor")
        self.tabela.column("indicador", width=330)
        self.tabela.column("valor", width=330)
        self.tabela.pack(fill="both", expand=True)

        self.quadro_grafico = ttk.Frame(self.area)
        self.fig = Figure(figsize=(7, 4), dpi=100)          # Cria a figura do matplotlib
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.quadro_grafico)        # Cria o canvas que liga a figura ao tkinter
        self.canvas.get_tk_widget().pack(fill="both", expand=True)            #Pega do canvas o componnente do tkinter e coloca no quadro do gráfico

        self.quadro_tabela.pack(fill="both", expand=True)   # começa mostrando a tabela
        return tela

    def trocar_arquivo(self):
        self.tela2.pack_forget()
        self.tela1.pack(fill="both", expand=True)

    def analisar(self):
        # 1) lê as datas digitadas
        try:
            inicio = pd.to_datetime(self.ed_inicio.get(), format="%d/%m/%Y")    # Lê o formato das datas
            fim = pd.to_datetime(self.ed_fim.get(), format="%d/%m/%Y")
        except ValueError:
            messagebox.showwarning("Atenção", "Digite as datas no formato dd/mm/aaaa.")
            return
        if inicio > fim:
            messagebox.showwarning("Atenção", "A data inicial não pode ser maior que a final.")
            return

        # 2) filtra o período e descarta dias sem medição
        nome_param = self.cb_param.get()
        funcao, colunas = PARAMETROS[nome_param]          # Busca o par do parâmetro
        d = self.df[(self.df["time"] >= inicio) & (self.df["time"] <= fim)]
        d = d.dropna(subset=colunas)        # Remoção das linhas vazias
        if d.empty:
            messagebox.showinfo("Sem dados", "Não há dados para este período.")
            return

        # 3) calcula e mostra
        tabela, series = funcao(d)

        for linha in self.tabela.get_children():      # Limpa a tabela da análise anterior
            self.tabela.delete(linha)
        for indicador, valor in tabela:
            self.tabela.insert("", "end", values=(indicador, valor))   # Insere os valores na tabela

        desenhar_grafico(self.fig, nome_param, d["time"], series)
        self.canvas.draw()

        self.lb_titulo.config(text=nome_param + "  (" + data_br(d["time"].min()) +
                              " a " + data_br(d["time"].max()) + ")")
        self.mostrar("tabela")

    def alternar(self):
        if self.df is None or not self.lb_titulo.cget("text"):
            return    # ainda não há resultado para alternar
        self.mostrar("grafico" if self.mostrando == "tabela" else "tabela")

    def mostrar(self, qual):
        self.mostrando = qual
        self.quadro_tabela.pack_forget()
        self.quadro_grafico.pack_forget()
        if qual == "tabela":
            self.quadro_tabela.pack(fill="both", expand=True)
        else:
            self.quadro_grafico.pack(fill="both", expand=True)
            self.canvas.draw()


if __name__ == "__main__":    # Se o arquivo for executado diretamente, cria a janela do aplicativo
    App().mainloop()