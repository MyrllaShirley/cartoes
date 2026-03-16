import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import datetime
import os
import sys
from dateutil.relativedelta import relativedelta

# =========================================================
# 1. LOCALIZAÇÃO DO BANCO DE DADOS (cartoes.db)
# =========================================================
if getattr(sys, 'frozen', False):
    diretorio_atual = os.path.dirname(sys.executable)
else:
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))

caminho_banco = os.path.join(diretorio_atual, "cartoes.db")

# =========================================================
# 2. CONEXÃO E ESTRUTURA
# =========================================================
conn = sqlite3.connect(caminho_banco)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS compras(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    produto TEXT,
    valor REAL,
    data TEXT,
    cartao TEXT,
    parcela INTEGER,
    total_parcelas INTEGER
)
""")
conn.commit()

id_edicao = None

# =========================================================
# 3. FUNÇÕES DO SISTEMA
# =========================================================
def limpar_campos():
    global id_edicao
    id_edicao = None
    nome_entry.set("")
    produto_entry.set("")
    valor_entry.delete(0, tk.END)
    data_entry.delete(0, tk.END)
    data_entry.insert(0, datetime.datetime.now().strftime("%d/%m/%Y"))
    parcelas_entry.delete(0, tk.END)
    parcelas_entry.insert(0, "1")
    btn_cadastrar.config(text="SALVAR", bg="#D5F5E3")

def carregar_listas(event=None):
    cur.execute("SELECT DISTINCT nome FROM compras WHERE nome != '' ORDER BY nome ASC")
    nome_entry['values'] = [str(i[0]) for i in cur.fetchall()]
    cur.execute("SELECT DISTINCT produto FROM compras WHERE produto != '' ORDER BY produto ASC")
    produto_entry['values'] = [str(i[0]) for i in cur.fetchall()]

def cadastrar(event=None):
    global id_edicao
    try:
        nome = nome_entry.get().strip()
        produto = produto_entry.get().strip()
        if not nome or not produto: return

        valor_parc = float(valor_entry.get().replace(',', '.'))
        data_ini = data_entry.get()
        cartao = cartao_var.get()
        total_p = int(parcelas_entry.get())

        if id_edicao:
            cur.execute("""UPDATE compras SET nome=?, produto=?, valor=?, data=?, cartao=?, total_parcelas=? 
                        WHERE id=?""", (nome, produto, valor_parc, data_ini, cartao, total_p, id_edicao))
        else:
            data_dt = datetime.datetime.strptime(data_ini, "%d/%m/%Y")
            for i in range(total_p):
                vencimento = (data_dt + relativedelta(months=i)).strftime("%d/%m/%Y")
                cur.execute("""INSERT INTO compras (nome, produto, valor, data, cartao, parcela, total_parcelas)
                            VALUES (?, ?, ?, ?, ?, ?, ?)""", (nome, produto, valor_parc, vencimento, cartao, i + 1, total_p))
        
        conn.commit()
        limpar_campos(); carregar_listas(); atualizar()
    except Exception:
        messagebox.showwarning("Aviso", "Verifique Valor e Data (DD/MM/AAAA)")

def atualizar(event=None):
    tree.delete(*tree.get_children())
    exib = filtro_exibicao_var.get()
    cart_f = filtro_cartao_var.get()
    busca = busca_entry.get().lower().strip()
    mes_ref = datetime.datetime.now().strftime("%m/%Y")

    query = "SELECT id, nome, produto, valor, data, parcela, total_parcelas, cartao FROM compras WHERE 1=1"
    params = []
    if exib == "Mês Atual":
        query += " AND data LIKE ?"
        params.append('%' + mes_ref)
    if cart_f != "Todos":
        query += " AND cartao = ?"
        params.append(cart_f)
    
    rows = cur.execute(query, params).fetchall()
    total_fatura = 0.0
    for r in rows:
        if busca in r[1].lower():
            parc_str = f"{r[5]}/{r[6]}"
            restam = int(r[6]) - int(r[5])
            tree.insert("", "end", values=(r[0], r[1], r[2], f"R$ {r[3]:.2f}", r[4], parc_str, restam), tags=(r[7],))
            total_fatura += r[3]
    lbl_fatura.config(text=f"Total: R$ {total_fatura:.2f}")

    if busca:
        cur.execute("SELECT SUM(valor) FROM compras WHERE LOWER(nome) = ?", (busca,))
        res = cur.fetchone()[0]
        lbl_pessoal.config(text=f"Total de {busca.capitalize()}: R$ {res if res else 0:.2f}", fg="blue")
    else:
        lbl_pessoal.config(text="Pesquise para ver o total.", fg="black")

def preparar_edicao():
    global id_edicao
    sel = tree.selection()
    if not sel: return
    item = tree.item(sel[0])['values']
    id_edicao = item[0]
    nome_entry.set(item[1]); produto_entry.set(item[2])
    valor_entry.delete(0, tk.END); valor_entry.insert(0, str(item[3]).replace("R$ ", "").replace(",", "."))
    data_entry.delete(0, tk.END); data_entry.insert(0, item[4])
    total_p = str(item[5]).split('/')[-1]
    parcelas_entry.delete(0, tk.END); parcelas_entry.insert(0, total_p)
    btn_cadastrar.config(text="SALVAR ALTERAÇÃO", bg="#F7DC6F")

def deletar():
    sel = tree.selection()
    if not sel: return
    if messagebox.askyesno("Confirmar", "Eliminar selecionados?"):
        for i in sel: cur.execute("DELETE FROM compras WHERE id=?", (tree.item(i, 'values')[0],))
        conn.commit(); atualizar(); carregar_listas()

# =========================================================
# 4. INTERFACE
# =========================================================
janela = tk.Tk()
janela.title("Gestão Financeira Profissional")
janela.geometry("1080x650")
janela.bind('<Return>', cadastrar)

# Variáveis de Controle (Criadas primeiro)
filtro_exibicao_var = tk.StringVar(value="Ver Tudo")
filtro_cartao_var = tk.StringVar(value="Todos")
cartao_var = tk.StringVar(value="Nubank")

# --- ÁREA DE CADASTRO ---
f_cad = tk.LabelFrame(janela, text=" Cadastro ", padx=10, pady=5)
f_cad.place(x=10, y=5, width=1060, height=100)

tk.Label(f_cad, text="Nome").grid(row=0, column=0, sticky="w")
nome_entry = ttk.Combobox(f_cad, width=22); nome_entry.grid(row=1, column=0, padx=2)
nome_entry.bind('<Button-1>', carregar_listas)

tk.Label(f_cad, text="Produto").grid(row=0, column=1, sticky="w")
produto_entry = ttk.Combobox(f_cad, width=18); produto_entry.grid(row=1, column=1, padx=2)
produto_entry.bind('<Button-1>', carregar_listas)

tk.Label(f_cad, text="Valor Parcela").grid(row=0, column=2, sticky="w")
valor_entry = tk.Entry(f_cad, width=12); valor_entry.grid(row=1, column=2, padx=2)

tk.Label(f_cad, text="Data").grid(row=0, column=3, sticky="w")
data_entry = tk.Entry(f_cad, width=12); data_entry.grid(row=1, column=3, padx=2)
data_entry.insert(0, datetime.datetime.now().strftime("%d/%m/%Y"))

tk.Label(f_cad, text="Parc.").grid(row=0, column=4, sticky="w")
parcelas_entry = tk.Entry(f_cad, width=6); parcelas_entry.grid(row=1, column=4, padx=2); parcelas_entry.insert(0, "1")

tk.Label(f_cad, text="Cartão").grid(row=0, column=5, sticky="w")
ttk.Combobox(f_cad, textvariable=cartao_var, values=["Picpay-My", "Picpay-Martha", "Santander", "Nubank", "BB"], width=12, state="readonly").grid(row=1, column=5, padx=2)

btn_cadastrar = tk.Button(f_cad, text="SALVAR", bg="#D5F5E3", font="bold", command=cadastrar)
btn_cadastrar.grid(row=1, column=6, padx=5)

# --- ÁREA DE FILTROS ---
tk.Label(janela, text="Pesquisar:", font="bold").place(x=15, y=115)
busca_entry = tk.Entry(janela, width=20); busca_entry.place(x=100, y=115); busca_entry.bind("<KeyRelease>", atualizar)

tk.Label(janela, text="Exibição:").place(x=230, y=115)
cb_exib = ttk.Combobox(janela, textvariable=filtro_exibicao_var, values=["Mês Atual", "Ver Tudo"], width=10, state="readonly")
cb_exib.place(x=285, y=115); cb_exib.bind("<<ComboboxSelected>>", atualizar)

tk.Label(janela, text="Cartão:").place(x=400, y=115)
cb_cart = ttk.Combobox(janela, textvariable=filtro_cartao_var, values=["Todos", "Picpay-My", "Picpay-Martha", "Santander", "Nubank", "BB"], width=12, state="readonly")
cb_cart.place(x=450, y=115); cb_cart.bind("<<ComboboxSelected>>", atualizar)

lbl_fatura = tk.Label(janela, text="Total: R$ 0.00", fg="darkgreen", font=("Arial", 11, "bold"))
lbl_fatura.place(x=15, y=145)

lbl_pessoal = tk.Label(janela, text="Pesquise um nome.", font=("Arial", 10, "bold"))
lbl_pessoal.place(x=400, y=145)

# --- TABELA ---
frame_tree = tk.Frame(janela)
frame_tree.place(x=10, y=175, width=1060, height=380)
cols = ("ID", "Nome", "Produto", "Vlr Parcela", "Vencimento", "Parcela", "Restam")
tree = ttk.Treeview(frame_tree, columns=cols, show="headings")
for c in cols: tree.heading(c, text=c); tree.column(c, width=100, anchor="center")
tree.pack(side="left", fill="both", expand=True)

# --- BOTÕES DE AÇÃO ---
tk.Button(janela, text="LIMPAR", command=limpar_campos).place(x=15, y=570)
tk.Button(janela, text="EDITAR SELECIONADO", bg="#D6EAF8", command=preparar_edicao).place(x=150, y=570)
tk.Button(janela, text="ELIMINAR SELECIONADOS", bg="#FADBD8", command=deletar).place(x=320, y=570)

# Cores por cartão
cores = {"Nubank": "#E8DAEF", "Santander": "#FADBD8", "BB": "#FCF3CF", "Picpay-My": "#D5F5E3", "Picpay-Martha": "#D6EAF8"}
for c, cor in cores.items(): tree.tag_configure(c, background=cor)

# --- INICIALIZAÇÃO ---
limpar_campos()
carregar_listas()
atualizar() # Agora funciona sem erro!
janela.mainloop()