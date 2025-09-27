import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import sqlite3
import re

class SistemaClinica:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Gestão - Clínica de Fisioterapia")
        self.root.geometry("1000x650")
        self.root.configure(bg='#f0f8ff')
        
        # Cores padrão
        self.cor_principal = '#4682b4'
        self.cor_secundaria = '#87ceeb'
        self.cor_destaque = '#ff6347'
        self.cor_texto = '#2f4f4f'
        self.cor_fundo = '#f0f8ff'
        self.cor_sucesso = '#2e8b57'
        self.cor_alerta = '#ffa500'
        
        # Variável para armazenar cliente selecionado para edição
        self.cliente_editando = None
        
        # Conexão com o banco de dados
        self.conectar_banco()
        
        # Interface principal
        self.criar_interface()
        
        # Carregar dados
        self.carregar_clientes()
        self.calcular_balanco()
    
    def conectar_banco(self):
        self.conn = sqlite3.connect('clinica.db')
        self.c = self.conn.cursor()
        
        # Criar tabelas se não existirem
        self.c.execute('''CREATE TABLE IF NOT EXISTS clientes
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      nome TEXT NOT NULL,
                      cpf TEXT UNIQUE NOT NULL,
                      sessoes INTEGER DEFAULT 0,
                      valor_sessao REAL DEFAULT 0,
                      data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        self.c.execute('''CREATE TABLE IF NOT EXISTS transacoes
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      tipo TEXT NOT NULL,
                      valor REAL NOT NULL,
                      descricao TEXT,
                      data TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        self.conn.commit()
    
    def criar_interface(self):
        # Frame principal
        main_frame = tk.Frame(self.root, bg=self.cor_fundo)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Título
        titulo = tk.Label(main_frame, text="Sistema de Gestão - Clínica de Fisioterapia", 
                         font=('Arial', 16, 'bold'), fg=self.cor_principal, bg=self.cor_fundo)
        titulo.grid(row=0, column=0, columnspan=2, pady=10)
        
        # Frame de cadastro
        frame_cadastro = tk.LabelFrame(main_frame, text="Cadastro/Edição de Clientes", 
                                      font=('Arial', 12, 'bold'), fg=self.cor_texto, bg=self.cor_fundo)
        frame_cadastro.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)
        
        # Campos de cadastro
        labels = ['Nome:', 'CPF:', 'Sessões:', 'Valor por Sessão (R$):']
        self.entries = {}
        
        for i, label in enumerate(labels):
            lbl = tk.Label(frame_cadastro, text=label, font=('Arial', 10), 
                          bg=self.cor_fundo, fg=self.cor_texto)
            lbl.grid(row=i, column=0, sticky='e', padx=5, pady=5)
            
            entry = tk.Entry(frame_cadastro, font=('Arial', 10), width=30)
            entry.grid(row=i, column=1, padx=5, pady=5)
            self.entries[label] = entry
        
        # Botões de cadastro/edição
        btn_frame = tk.Frame(frame_cadastro, bg=self.cor_fundo)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        btn_cadastrar = tk.Button(btn_frame, text="Cadastrar", command=self.cadastrar_cliente,
                                 bg=self.cor_principal, fg='white', font=('Arial', 10, 'bold'))
        btn_cadastrar.pack(side=tk.LEFT, padx=5)
        
        btn_editar = tk.Button(btn_frame, text="Editar", command=self.preparar_edicao,
                              bg=self.cor_alerta, fg='white', font=('Arial', 10))
        btn_editar.pack(side=tk.LEFT, padx=5)
        
        btn_salvar_edicao = tk.Button(btn_frame, text="Salvar Edição", command=self.salvar_edicao,
                                     bg=self.cor_sucesso, fg='white', font=('Arial', 10))
        btn_salvar_edicao.pack(side=tk.LEFT, padx=5)
        
        btn_limpar = tk.Button(btn_frame, text="Limpar", command=self.limpar_campos,
                              bg=self.cor_secundaria, fg='white', font=('Arial', 10))
        btn_limpar.pack(side=tk.LEFT, padx=5)
        
        # Frame de listagem
        frame_lista = tk.LabelFrame(main_frame, text="Clientes Cadastrados", 
                                   font=('Arial', 12, 'bold'), fg=self.cor_texto, bg=self.cor_fundo)
        frame_lista.grid(row=2, column=0, sticky='nsew', padx=5, pady=5)
        
        # Treeview para listar clientes
        columns = ('ID', 'Nome', 'CPF', 'Sessões', 'Valor Sessão', 'Total')
        self.tree = ttk.Treeview(frame_lista, columns=columns, show='headings', height=10)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        
        self.tree.column('Nome', width=200)
        self.tree.column('CPF', width=120)
        
        scrollbar = ttk.Scrollbar(frame_lista, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        # Botões de ação para a lista
        btn_lista_frame = tk.Frame(frame_lista, bg=self.cor_fundo)
        btn_lista_frame.grid(row=1, column=0, columnspan=2, pady=5)
        
        btn_excluir = tk.Button(btn_lista_frame, text="Excluir Cliente Selecionado", 
                               command=self.excluir_cliente, bg=self.cor_destaque, fg='white')
        btn_excluir.pack(side=tk.LEFT, padx=5)
        
        # Frame de balanço
        frame_balanco = tk.LabelFrame(main_frame, text="Balanço Financeiro", 
                                     font=('Arial', 12, 'bold'), fg=self.cor_texto, bg=self.cor_fundo)
        frame_balanco.grid(row=1, column=1, rowspan=2, sticky='nsew', padx=5, pady=5)
        
        # Labels de balanço
        self.lbl_entradas = tk.Label(frame_balanco, text="Entradas: R$ 0,00", 
                                    font=('Arial', 12), bg=self.cor_fundo, fg='green')
        self.lbl_entradas.pack(pady=5, anchor='w')
        
        self.lbl_saidas = tk.Label(frame_balanco, text="Saídas: R$ 0,00", 
                                  font=('Arial', 12), bg=self.cor_fundo, fg='red')
        self.lbl_saidas.pack(pady=5, anchor='w')
        
        self.lbl_saldo = tk.Label(frame_balanco, text="Saldo: R$ 0,00", 
                                 font=('Arial', 14, 'bold'), bg=self.cor_fundo, fg=self.cor_principal)
        self.lbl_saldo.pack(pady=10, anchor='w')
        
        # Frame de transações
        frame_transacoes = tk.Frame(frame_balanco, bg=self.cor_fundo)
        frame_transacoes.pack(fill=tk.X, pady=10)
        
        lbl_valor = tk.Label(frame_transacoes, text="Valor (R$):", bg=self.cor_fundo)
        lbl_valor.grid(row=0, column=0, padx=5)
        
        self.entry_valor = tk.Entry(frame_transacoes, width=15)
        self.entry_valor.grid(row=0, column=1, padx=5)
        
        lbl_desc = tk.Label(frame_transacoes, text="Descrição:", bg=self.cor_fundo)
        lbl_desc.grid(row=0, column=2, padx=5)
        
        self.entry_desc = tk.Entry(frame_transacoes, width=20)
        self.entry_desc.grid(row=0, column=3, padx=5)
        
        btn_entrada = tk.Button(frame_transacoes, text="Registrar Entrada", 
                               command=lambda: self.registrar_transacao('entrada'),
                               bg='green', fg='white')
        btn_entrada.grid(row=0, column=4, padx=5)
        
        btn_saida = tk.Button(frame_transacoes, text="Registrar Saída", 
                             command=lambda: self.registrar_transacao('saida'),
                             bg='red', fg='white')
        btn_saida.grid(row=0, column=5, padx=5)
        
        # Configurar weights para responsividade
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        frame_lista.columnconfigure(0, weight=1)
        frame_lista.rowconfigure(0, weight=1)
    
    def cadastrar_cliente(self):
        nome = self.entries['Nome:'].get().strip()
        cpf = self.entries['CPF:'].get().strip()
        sessoes = self.entries['Sessões:'].get().strip()
        valor = self.entries['Valor por Sessão (R$):'].get().strip()
        
        # Validações
        if not nome or not cpf or not sessoes or not valor:
            messagebox.showerror("Erro", "Todos os campos são obrigatórios!")
            return
        
        if not self.validar_cpf(cpf):
            messagebox.showerror("Erro", "CPF inválido!")
            return
        
        try:
            sessoes = int(sessoes)
            valor = float(valor)
            
            if sessoes <= 0 or valor <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erro", "Sessões e Valor devem ser números positivos!")
            return
        
        # Inserir no banco de dados
        try:
            self.c.execute("INSERT INTO clientes (nome, cpf, sessoes, valor_sessao) VALUES (?, ?, ?, ?)",
                          (nome, cpf, sessoes, valor))
            self.conn.commit()
            
            # Registrar a entrada de dinheiro das sessões
            total = sessoes * valor
            self.c.execute("INSERT INTO transacoes (tipo, valor, descricao) VALUES (?, ?, ?)",
                          ('entrada', total, f"Sessões de {nome}"))
            self.conn.commit()
            
            messagebox.showinfo("Sucesso", "Cliente cadastrado com sucesso!")
            self.limpar_campos()
            self.carregar_clientes()
            self.calcular_balanco()
            
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "CPF já cadastrado!")
    
    def preparar_edicao(self):
        # Obter item selecionado na treeview
        selecionado = self.tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione um cliente para editar!")
            return
        
        # Obter dados do cliente selecionado
        item = self.tree.item(selecionado[0])
        valores = item['values']
        
        # Preencher os campos com os dados do cliente
        self.entries['Nome:'].delete(0, tk.END)
        self.entries['Nome:'].insert(0, valores[1])
        
        self.entries['CPF:'].delete(0, tk.END)
        self.entries['CPF:'].insert(0, valores[2])
        
        self.entries['Sessões:'].delete(0, tk.END)
        self.entries['Sessões:'].insert(0, valores[3])
        
        self.entries['Valor por Sessão (R$):'].delete(0, tk.END)
        # Remover "R$ " do valor para edição
        valor_sessao = valores[4].replace("R$ ", "")
        self.entries['Valor por Sessão (R$):'].insert(0, valor_sessao)
        
        # Armazenar o ID do cliente que está sendo editado
        self.cliente_editando = valores[0]
    
    def salvar_edicao(self):
        if not self.cliente_editando:
            messagebox.showwarning("Aviso", "Nenhum cliente selecionado para edição!")
            return
        
        nome = self.entries['Nome:'].get().strip()
        cpf = self.entries['CPF:'].get().strip()
        sessoes = self.entries['Sessões:'].get().strip()
        valor = self.entries['Valor por Sessão (R$):'].get().strip()
        
        # Validações
        if not nome or not cpf or not sessoes or not valor:
            messagebox.showerror("Erro", "Todos os campos são obrigatórios!")
            return
        
        if not self.validar_cpf(cpf):
            messagebox.showerror("Erro", "CPF inválido!")
            return
        
        try:
            sessoes = int(sessoes)
            valor = float(valor)
            
            if sessoes <= 0 or valor <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erro", "Sessões e Valor devem ser números positivos!")
            return
        
        # Atualizar no banco de dados
        try:
            # Primeiro, buscar os valores antigos para calcular a diferença
            self.c.execute("SELECT sessoes, valor_sessao FROM clientes WHERE id = ?", (self.cliente_editando,))
            cliente_antigo = self.c.fetchone()
            
            sessoes_antigas = cliente_antigo[0]
            valor_antigo = cliente_antigo[1]
            total_antigo = sessoes_antigas * valor_antigo
            
            # Atualizar os dados do cliente
            self.c.execute("UPDATE clientes SET nome = ?, cpf = ?, sessoes = ?, valor_sessao = ? WHERE id = ?",
                          (nome, cpf, sessoes, valor, self.cliente_editando))
            self.conn.commit()
            
            # Calcular a diferença no valor total
            total_novo = sessoes * valor
            diferenca = total_novo - total_antigo
            
            # Se houver diferença, atualizar as transações
            if diferenca != 0:
                # Remover a transação antiga
                self.c.execute("DELETE FROM transacoes WHERE descricao = ?", (f"Sessões de {nome}",))
                
                # Adicionar a nova transação
                self.c.execute("INSERT INTO transacoes (tipo, valor, descricao) VALUES (?, ?, ?)",
                              ('entrada', total_novo, f"Sessões de {nome}"))
                self.conn.commit()
            
            messagebox.showinfo("Sucesso", "Cliente atualizado com sucesso!")
            self.limpar_campos()
            self.cliente_editando = None
            self.carregar_clientes()
            self.calcular_balanco()
            
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "CPF já cadastrado em outro cliente!")
    
    def excluir_cliente(self):
        # Obter item selecionado na treeview
        selecionado = self.tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione um cliente para excluir!")
            return
        
        # Confirmar exclusão
        item = self.tree.item(selecionado[0])
        nome_cliente = item['values'][1]
        
        resposta = messagebox.askyesno(
            "Confirmar Exclusão", 
            f"Tem certeza que deseja excluir o cliente '{nome_cliente}'?\nEsta ação não pode ser desfeita."
        )
        
        if resposta:
            # Obter ID do cliente
            id_cliente = item['values'][0]
            
            # Remover transações associadas a este cliente
            self.c.execute("DELETE FROM transacoes WHERE descricao = ?", (f"Sessões de {nome_cliente}",))
            
            # Excluir o cliente
            self.c.execute("DELETE FROM clientes WHERE id = ?", (id_cliente,))
            self.conn.commit()
            
            messagebox.showinfo("Sucesso", "Cliente excluído com sucesso!")
            self.carregar_clientes()
            self.calcular_balanco()
    
    def validar_cpf(self, cpf):
        # Remove caracteres não numéricos
        cpf = re.sub(r'[^0-9]', '', cpf)
        
        # Verifica se tem 11 dígitos
        if len(cpf) != 11:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Cálculo do primeiro dígito verificador
        soma = 0
        for i in range(9):
            soma += int(cpf[i]) * (10 - i)
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        # Cálculo do segundo dígito verificador
        soma = 0
        for i in range(10):
            soma += int(cpf[i]) * (11 - i)
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        # Verifica se os dígitos calculados conferem com os informados
        return int(cpf[9]) == digito1 and int(cpf[10]) == digito2
    
    def limpar_campos(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.cliente_editando = None
    
    def carregar_clientes(self):
        # Limpar treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Buscar clientes no banco
        self.c.execute("SELECT id, nome, cpf, sessoes, valor_sessao FROM clientes ORDER BY nome")
        clientes = self.c.fetchall()
        
        # Adicionar à treeview
        for cliente in clientes:
            total = cliente[3] * cliente[4]
            self.tree.insert('', tk.END, values=(
                cliente[0], cliente[1], cliente[2], cliente[3], 
                f"R$ {cliente[4]:.2f}", f"R$ {total:.2f}"
            ))
    
    def registrar_transacao(self, tipo):
        valor = self.entry_valor.get().strip()
        descricao = self.entry_desc.get().strip()
        
        if not valor or not descricao:
            messagebox.showerror("Erro", "Valor e descrição são obrigatórios!")
            return
        
        try:
            valor = float(valor)
            if valor <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erro", "Valor deve ser um número positivo!")
            return
        
        self.c.execute("INSERT INTO transacoes (tipo, valor, descricao) VALUES (?, ?, ?)",
                      (tipo, valor, descricao))
        self.conn.commit()
        
        messagebox.showinfo("Sucesso", f"{tipo.capitalize()} registrada com sucesso!")
        self.entry_valor.delete(0, tk.END)
        self.entry_desc.delete(0, tk.END)
        self.calcular_balanco()
    
    def calcular_balanco(self):
        # Calcular entradas (sessões + transações de entrada)
        self.c.execute("SELECT COALESCE(SUM(valor), 0) FROM transacoes WHERE tipo = 'entrada'")
        entradas = self.c.fetchone()[0]
        
        # Calcular saídas (transações de saída)
        self.c.execute("SELECT COALESCE(SUM(valor), 0) FROM transacoes WHERE tipo = 'saida'")
        saidas = self.c.fetchone()[0]
        
        # Calcular saldo
        saldo = entradas - saidas
        
        # Atualizar labels
        self.lbl_entradas.config(text=f"Entradas: R$ {entradas:.2f}")
        self.lbl_saidas.config(text=f"Saídas: R$ {saidas:.2f}")
        self.lbl_saldo.config(text=f"Saldo: R$ {saldo:.2f}")
        
        # Mudar cor do saldo conforme valor
        if saldo < 0:
            self.lbl_saldo.config(fg='red')
        else:
            self.lbl_saldo.config(fg=self.cor_principal)

if __name__ == "__main__":
    root = tk.Tk()
    app = SistemaClinica(root)
    root.mainloop()