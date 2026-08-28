"""
Comparador de Estrutura de Bancos Firebird (HOST_completo x HOST_quebrado)
----------------------------------------------------------------------------
Objetivo: conectar diretamente em dois bancos Firebird (via lib fdb, sem
precisar chamar isql/gbak pelo cmd) e comparar tabelas, campos, índices,
procedures, triggers e generators, apontando o que está faltando ou
diferente entre eles.

Requisitos:
    pip install fdb --break-system-packages   (ou apenas "pip install fdb" fora do Linux)
    fbclient.dll (64-bit) acessível no PATH do Windows ou na mesma pasta do script/exe.

Autor: base de estudo para Gustavo - Tecnoinfo
"""

import fdb
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from datetime import datetime


# ---------------------------------------------------------------------------
# 1) CAMADA DE ACESSO AO BANCO
#    Aqui a gente troca o "isql -x > arquivo.sql" por consultas diretas
#    nas tabelas de sistema do Firebird (RDB$...). Isso elimina a
#    necessidade do cmd por completo.
# ---------------------------------------------------------------------------

def conectar(dsn, usuario, senha, charset="WIN1252"):
    """
    dsn: string de conexão, ex: 'localhost:C:/bases/HOST_completo.fdb'
         ou apenas o caminho se o Firebird estiver rodando local/embedded.
    """
    return fdb.connect(dsn=dsn, user=usuario, password=senha, charset=charset)


def listar_tabelas(con):
    """Retorna a lista de tabelas de usuário (ignora tabelas de sistema)."""
    cur = con.cursor()
    cur.execute("""
        SELECT TRIM(RDB$RELATION_NAME)
        FROM RDB$RELATIONS
        WHERE RDB$SYSTEM_FLAG = 0
          AND RDB$VIEW_BLR IS NULL
        ORDER BY 1
    """)
    return [row[0] for row in cur.fetchall()]


def listar_campos(con, tabela):
    """Retorna dict {nome_campo: (tipo, tamanho, precisao, escala, obrigatorio)}."""
    cur = con.cursor()
    cur.execute("""
        SELECT TRIM(rf.RDB$FIELD_NAME), f.RDB$FIELD_TYPE, f.RDB$FIELD_LENGTH,
               f.RDB$FIELD_PRECISION, f.RDB$FIELD_SCALE, rf.RDB$NULL_FLAG
        FROM RDB$RELATION_FIELDS rf
        JOIN RDB$FIELDS f ON rf.RDB$FIELD_SOURCE = f.RDB$FIELD_NAME
        WHERE rf.RDB$RELATION_NAME = ?
        ORDER BY rf.RDB$FIELD_POSITION
    """, (tabela,))
    campos = {}
    for nome, tipo, tam, prec, esc, obrig in cur.fetchall():
        campos[nome] = (tipo, tam, prec, esc, obrig)
    return campos


def listar_indices(con, tabela):
    cur = con.cursor()
    cur.execute("""
        SELECT TRIM(RDB$INDEX_NAME)
        FROM RDB$INDICES
        WHERE RDB$RELATION_NAME = ?
          AND (RDB$SYSTEM_FLAG = 0 OR RDB$SYSTEM_FLAG IS NULL)
    """, (tabela,))
    return {row[0] for row in cur.fetchall()}


def listar_procedures(con):
    cur = con.cursor()
    cur.execute("SELECT TRIM(RDB$PROCEDURE_NAME) FROM RDB$PROCEDURES")
    return {row[0] for row in cur.fetchall()}


def listar_triggers(con):
    cur = con.cursor()
    cur.execute("""
        SELECT TRIM(RDB$TRIGGER_NAME) FROM RDB$TRIGGERS
        WHERE RDB$SYSTEM_FLAG = 0
    """)
    return {row[0] for row in cur.fetchall()}


def listar_generators(con):
    cur = con.cursor()
    cur.execute("""
        SELECT TRIM(RDB$GENERATOR_NAME) FROM RDB$GENERATORS
        WHERE RDB$SYSTEM_FLAG = 0
    """)
    return {row[0] for row in cur.fetchall()}


def extrair_schema(con, progresso_callback=None):
    """Monta um retrato completo da estrutura do banco em memória (dict)."""
    schema = {"tabelas": {}, "procedures": set(), "triggers": set(), "generators": set()}

    tabelas = listar_tabelas(con)
    total = len(tabelas)
    for i, tabela in enumerate(tabelas, start=1):
        schema["tabelas"][tabela] = {
            "campos": listar_campos(con, tabela),
            "indices": listar_indices(con, tabela),
        }
        if progresso_callback:
            progresso_callback(i, total, tabela)

    schema["procedures"] = listar_procedures(con)
    schema["triggers"] = listar_triggers(con)
    schema["generators"] = listar_generators(con)
    return schema


# ---------------------------------------------------------------------------
# 2) CAMADA DE COMPARAÇÃO
#    Compara o schema do banco "completo" (referência) com o "quebrado"
#    e monta um relatório em texto.
# ---------------------------------------------------------------------------

def comparar_schemas(schema_completo, schema_quebrado):
    linhas = []
    linhas.append(f"Relatório de comparação - gerado em {datetime.now():%d/%m/%Y %H:%M:%S}")
    linhas.append("=" * 70)

    tabelas_completo = set(schema_completo["tabelas"].keys())
    tabelas_quebrado = set(schema_quebrado["tabelas"].keys())

    faltando = sorted(tabelas_completo - tabelas_quebrado)
    extras = sorted(tabelas_quebrado - tabelas_completo)

    linhas.append(f"\nTabelas no completo: {len(tabelas_completo)} | no quebrado: {len(tabelas_quebrado)}")

    if faltando:
        linhas.append(f"\n[TABELAS FALTANDO NO QUEBRADO] ({len(faltando)})")
        for t in faltando:
            linhas.append(f"  - {t}")
    else:
        linhas.append("\n[TABELAS FALTANDO NO QUEBRADO] nenhuma")

    if extras:
        linhas.append(f"\n[TABELAS EXTRAS NO QUEBRADO] ({len(extras)})")
        for t in extras:
            linhas.append(f"  - {t}")

    # Para as tabelas que existem nos dois, compara campos e índices
    comuns = sorted(tabelas_completo & tabelas_quebrado)
    linhas.append(f"\n[DIFERENÇAS EM TABELAS COMUNS] ({len(comuns)} tabelas verificadas)")
    alguma_diferenca = False
    for tabela in comuns:
        campos_c = set(schema_completo["tabelas"][tabela]["campos"].keys())
        campos_q = set(schema_quebrado["tabelas"][tabela]["campos"].keys())
        campos_faltando = sorted(campos_c - campos_q)

        idx_c = schema_completo["tabelas"][tabela]["indices"]
        idx_q = schema_quebrado["tabelas"][tabela]["indices"]
        idx_faltando = sorted(idx_c - idx_q)

        if campos_faltando or idx_faltando:
            alguma_diferenca = True
            linhas.append(f"\n  Tabela: {tabela}")
            if campos_faltando:
                linhas.append(f"    Campos faltando: {', '.join(campos_faltando)}")
            if idx_faltando:
                linhas.append(f"    Índices faltando: {', '.join(idx_faltando)}")

    if not alguma_diferenca:
        linhas.append("  Nenhuma diferença de campos/índices nas tabelas comuns.")

    # Procedures, triggers, generators
    for chave, titulo in (("procedures", "STORED PROCEDURES"),
                           ("triggers", "TRIGGERS"),
                           ("generators", "GENERATORS/SEQUENCES")):
        faltando_obj = sorted(schema_completo[chave] - schema_quebrado[chave])
        linhas.append(f"\n[{titulo} FALTANDO NO QUEBRADO] ({len(faltando_obj)})")
        for o in faltando_obj:
            linhas.append(f"  - {o}")
        if not faltando_obj:
            linhas[-1] = f"[{titulo} FALTANDO NO QUEBRADO] nenhuma"
            linhas.pop()  # remove a linha vazia duplicada quando não há faltas

    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# 3) INTERFACE GRÁFICA (tkinter)
#    Substitui os comandos digitados no cmd por campos e botões.
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Comparador de Bancos Firebird")
        self.geometry("700x500")
        self.resizable(True, True)

        self.var_db1 = tk.StringVar()
        self.var_db2 = tk.StringVar()
        self.var_user = tk.StringVar(value="SYSDBA")
        self.var_pass = tk.StringVar(value="masterkey")
        self.var_charset = tk.StringVar(value="WIN1252")

        self._montar_widgets()

    def _montar_widgets(self):
        pad = {"padx": 8, "pady": 4}

        frame_top = ttk.LabelFrame(self, text="Bancos a comparar")
        frame_top.pack(fill="x", **pad)

        self._linha_arquivo(frame_top, "Banco COMPLETO (referência):", self.var_db1, 0)
        self._linha_arquivo(frame_top, "Banco QUEBRADO (a diagnosticar):", self.var_db2, 1)

        frame_cred = ttk.LabelFrame(self, text="Credenciais de conexão")
        frame_cred.pack(fill="x", **pad)

        ttk.Label(frame_cred, text="Usuário:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(frame_cred, textvariable=self.var_user, width=20).grid(row=0, column=1, **pad)

        ttk.Label(frame_cred, text="Senha:").grid(row=0, column=2, sticky="w", **pad)
        ttk.Entry(frame_cred, textvariable=self.var_pass, width=20, show="*").grid(row=0, column=3, **pad)

        ttk.Label(frame_cred, text="Charset:").grid(row=0, column=4, sticky="w", **pad)
        ttk.Entry(frame_cred, textvariable=self.var_charset, width=12).grid(row=0, column=5, **pad)

        frame_acoes = ttk.Frame(self)
        frame_acoes.pack(fill="x", **pad)

        self.btn_comparar = ttk.Button(frame_acoes, text="Comparar bancos", command=self.iniciar_comparacao)
        self.btn_comparar.pack(side="left", padx=8)

        self.btn_salvar = ttk.Button(frame_acoes, text="Salvar relatório (.txt)", command=self.salvar_relatorio, state="disabled")
        self.btn_salvar.pack(side="left", padx=8)

        self.progress = ttk.Progressbar(frame_acoes, mode="determinate", length=300)
        self.progress.pack(side="left", padx=12)

        self.lbl_status = ttk.Label(self, text="Aguardando...")
        self.lbl_status.pack(fill="x", padx=8)

        frame_out = ttk.LabelFrame(self, text="Resultado")
        frame_out.pack(fill="both", expand=True, **pad)

        self.txt_resultado = scrolledtext.ScrolledText(frame_out, wrap="word", font=("Consolas", 10))
        self.txt_resultado.pack(fill="both", expand=True)

        self.relatorio_atual = ""

    def _linha_arquivo(self, parent, rotulo, var, row):
        ttk.Label(parent, text=rotulo).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(parent, textvariable=var, width=60).grid(row=row, column=1, padx=8, pady=4)
        ttk.Button(parent, text="Procurar...",
                   command=lambda: self._escolher_arquivo(var)).grid(row=row, column=2, padx=8, pady=4)

    def _escolher_arquivo(self, var):
        caminho = filedialog.askopenfilename(
            title="Selecione o arquivo do banco Firebird (.fdb / .gdb)",
            filetypes=[("Banco Firebird", "*.fdb *.gdb"), ("Todos os arquivos", "*.*")]
        )
        if caminho:
            # Sugere formato local (sem host); o usuário pode editar para
            # "localhost:C:/caminho/banco.fdb" se estiver via rede/serviço.
            var.set(caminho)

    def iniciar_comparacao(self):
        db1, db2 = self.var_db1.get().strip(), self.var_db2.get().strip()
        if not db1 or not db2:
            messagebox.showwarning("Atenção", "Selecione os dois bancos antes de comparar.")
            return

        self.btn_comparar.config(state="disabled")
        self.btn_salvar.config(state="disabled")
        self.txt_resultado.delete("1.0", "end")
        self.lbl_status.config(text="Conectando e extraindo estrutura...")

        # Roda em thread separada para a interface não travar durante a extração
        thread = threading.Thread(target=self._executar_comparacao, args=(db1, db2), daemon=True)
        thread.start()

    def _executar_comparacao(self, db1, db2):
        try:
            usuario, senha, charset = self.var_user.get(), self.var_pass.get(), self.var_charset.get()

            con1 = conectar(db1, usuario, senha, charset)
            self._status("Conectado ao banco completo. Lendo estrutura...")
            schema1 = extrair_schema(con1, self._callback_progresso("Completo"))
            con1.close()

            con2 = conectar(db2, usuario, senha, charset)
            self._status("Conectado ao banco quebrado. Lendo estrutura...")
            schema2 = extrair_schema(con2, self._callback_progresso("Quebrado"))
            con2.close()

            self._status("Comparando estruturas...")
            relatorio = comparar_schemas(schema1, schema2)
            self.relatorio_atual = relatorio

            self.txt_resultado.after(0, self._mostrar_resultado, relatorio)

        except fdb.fbcore.DatabaseError as e:
            self._erro(f"Erro ao conectar/ler banco Firebird:\n{e}")
        except Exception as e:
            self._erro(f"Erro inesperado:\n{e}")
        finally:
            self.btn_comparar.after(0, lambda: self.btn_comparar.config(state="normal"))

    def _callback_progresso(self, rotulo):
        def callback(i, total, tabela_atual):
            def atualizar():
                self.progress["maximum"] = total
                self.progress["value"] = i
                self.lbl_status.config(text=f"[{rotulo}] lendo tabela {i}/{total}: {tabela_atual}")
            self.progress.after(0, atualizar)
        return callback

    def _status(self, texto):
        self.lbl_status.after(0, lambda: self.lbl_status.config(text=texto))

    def _mostrar_resultado(self, relatorio):
        self.txt_resultado.insert("1.0", relatorio)
        self.lbl_status.config(text="Comparação concluída.")
        self.btn_salvar.config(state="normal")
        self.progress["value"] = 0

    def _erro(self, mensagem):
        def mostrar():
            messagebox.showerror("Erro", mensagem)
            self.lbl_status.config(text="Falha na comparação.")
        self.lbl_status.after(0, mostrar)

    def salvar_relatorio(self):
        if not self.relatorio_atual:
            return
        caminho = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Arquivo de texto", "*.txt")],
            initialfile="relatorio_comparacao_firebird.txt"
        )
        if caminho:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(self.relatorio_atual)
            messagebox.showinfo("Salvo", f"Relatório salvo em:\n{caminho}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
