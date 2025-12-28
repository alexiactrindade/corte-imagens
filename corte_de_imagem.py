import os
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff', '.webp')

class CortadorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Cortador de Imagens — 3 Etapas")
        self.geometry("780x560")
        self.minsize(760, 520)

        self.src_dir = tk.StringVar()
        self.dst_dir = tk.StringVar()
        self.keep_tree = tk.BooleanVar(value=True)

        self.selection_box = None
        self.first_image_path = None

        self.current_step = 0
        self.steps = []

        self._build_ui()

    def _build_ui(self):
        header = ttk.Frame(self, padding=(12, 10))
        header.pack(fill="x")
        ttk.Label(header, text="Cortador de Imagens", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(header, text="Siga as 3 etapas para selecionar e cortar suas imagens em lote.").pack(anchor="w")

        self.container = ttk.Frame(self, padding=(12, 0, 12, 12))
        self.container.pack(fill="both", expand=True)

        self._build_step1()
        self._build_step2()
        self._build_step3()

        nav = ttk.Frame(self, padding=(12, 8))
        nav.pack(fill="x")
        self.btn_prev = ttk.Button(nav, text="Voltar", command=self.go_prev, state="disabled")
        self.btn_prev.pack(side="left")
        self.btn_next = ttk.Button(nav, text="Próximo", command=self.go_next)
        self.btn_next.pack(side="right")

        self.show_step(0)

    def _build_step1(self):
        frame = ttk.Frame(self.container)
        self.steps.append(frame)

        ttk.Label(frame, text="1ª etapa — Seleção de pastas", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))

        origem_box = ttk.LabelFrame(frame, text="Pasta de imagens (origem)", padding=12)
        origem_box.pack(fill="x", pady=6)
        linha1 = ttk.Frame(origem_box)
        linha1.pack(fill="x", pady=4)
        ttk.Entry(linha1, textvariable=self.src_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(linha1, text="Procurar...", command=self.choose_src).pack(side="left", padx=(8, 0))

        destino_box = ttk.LabelFrame(frame, text="Pasta de saída (destino)", padding=12)
        destino_box.pack(fill="x", pady=6)
        linha2 = ttk.Frame(destino_box)
        linha2.pack(fill="x", pady=4)
        ttk.Entry(linha2, textvariable=self.dst_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(linha2, text="Procurar...", command=self.choose_dst).pack(side="left", padx=(8, 0))

        opts = ttk.LabelFrame(frame, text="Opções", padding=12)
        opts.pack(fill="x", pady=6)
        ttk.Checkbutton(opts, text="Manter a estrutura de subpastas na saída", variable=self.keep_tree).pack(anchor="w")

        tips = ttk.Frame(frame)
        tips.pack(fill="x", pady=(8, 0))
        ttk.Label(tips, text="Dica: as extensões aceitas incluem PNG, JPG, JPEG, BMP, TIFF e WEBP.").pack(anchor="w")

    def _build_step2(self):
        frame = ttk.Frame(self.container)
        self.steps.append(frame)

        ttk.Label(frame, text="2ª etapa — Selecionar área na 1ª imagem", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text="Abra a 1ª imagem da pasta de origem, desenhe um retângulo com o mouse e confirme a seleção.").pack(anchor="w")

        box = ttk.LabelFrame(frame, text="Seleção", padding=12)
        box.pack(fill="x", pady=8)
        self.lbl_sel_info = ttk.Label(box, text="Nenhuma seleção definida.")
        self.lbl_sel_info.pack(anchor="w", pady=(0, 8))

        btns = ttk.Frame(box)
        btns.pack(fill="x")
        ttk.Button(btns, text="Abrir imagem para selecionar área", command=self.open_selector).pack(side="left")
        # Removido o botão "Prévia do corte" já que a prévia é automática

    def _build_step3(self):
        frame = ttk.Frame(self.container)
        self.steps.append(frame)

        ttk.Label(frame, text="3ª etapa — Corte e salvamento", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text="Revise as informações e clique em Processar para iniciar.").pack(anchor="w")

        info = ttk.LabelFrame(frame, text="Resumo", padding=12)
        info.pack(fill="x", pady=8)
        self.lbl_summary = ttk.Label(info, justify="left")
        self.lbl_summary.pack(anchor="w")

        # Área de processamento com botão Processar
        process_box = ttk.LabelFrame(frame, text="Processamento", padding=12)
        process_box.pack(fill="x", pady=8)
        
        # Frame para os botões de ação
        action_buttons = ttk.Frame(process_box)
        action_buttons.pack(fill="x", pady=(0, 8))
        
        self.btn_process = ttk.Button(action_buttons, text="Processar", command=self.start_processing)
        self.btn_process.pack(side="left")
        
        self.btn_open_dst = ttk.Button(action_buttons, text="Abrir pasta de saída", command=self.open_dst, state="disabled")
        self.btn_open_dst.pack(side="left", padx=(8, 0))

        # Área de progresso
        prog_box = ttk.LabelFrame(frame, text="Progresso", padding=12)
        prog_box.pack(fill="both", expand=True, pady=8)
        self.progress = ttk.Progressbar(prog_box, mode="determinate")
        self.progress.pack(fill="x")
        self.lbl_prog = ttk.Label(prog_box, text="Aguardando...")
        self.lbl_prog.pack(anchor="w", pady=(6, 0))

        self.log = tk.Text(prog_box, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=(8, 0))

    def choose_src(self):
        path = filedialog.askdirectory(title="Selecione a pasta de origem")
        if path:
            self.src_dir.set(path)
            self.first_image_path = None
            self.selection_box = None
            self.lbl_sel_info.config(text="Nenhuma seleção definida.")

    def choose_dst(self):
        path = filedialog.askdirectory(title="Selecione a pasta de saída")
        if path:
            self.dst_dir.set(path)

    def show_step(self, idx):
        for i, frame in enumerate(self.steps):
            if i == idx:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self.current_step = idx
        self.btn_prev.config(state="normal" if idx > 0 else "disabled")
        self.btn_next.config(text="Próximo" if idx < len(self.steps) - 1 else "Concluir")

        if idx == 2:
            if self.selection_box:
                l, t, r, b = self.selection_box
                sbox = f"left={l}, top={t}, right={r}, bottom={b} (largura={r-l}, altura={b-t})"
            else:
                sbox = "(não definida)"
                
            summary = [
                f"Origem: {self.src_dir.get() or '(não selecionada)'}",
                f"Destino: {self.dst_dir.get() or '(não selecionada)'}",
                f"Manter estrutura de subpastas: {'Sim' if self.keep_tree.get() else 'Não'}",
                f"Área de corte: {sbox}",
            ]
            self.lbl_summary.config(text="\n".join(summary))

    def go_prev(self):
        self.show_step(self.current_step - 1)

    def go_next(self):
        if self.current_step == 0:
            if not self.src_dir.get():
                messagebox.showerror("Erro", "Selecione a pasta de origem.")
                return
            if not self.dst_dir.get():
                messagebox.showerror("Erro", "Selecione a pasta de saída.")
                return
        if self.current_step == 1:
            if not self.selection_box:
                messagebox.showerror("Erro", "Defina a seleção na 1ª imagem antes de avançar.")
                return

        if self.current_step < len(self.steps) - 1:
            self.show_step(self.current_step + 1)
        else:
            self.destroy()

    def _find_first_image(self):
        src = self.src_dir.get()
        if not src:
            return None
        for raiz, _, arquivos in os.walk(src):
            for nome in arquivos:
                if nome.lower().endswith(IMAGE_EXTS):
                    return os.path.join(raiz, nome)
        return None

    def open_selector(self):
        if not self.src_dir.get():
            messagebox.showerror("Erro", "Selecione a pasta de origem primeiro.")
            return
        self.first_image_path = self._find_first_image()
        if not self.first_image_path:
            messagebox.showerror("Erro", "Nenhuma imagem encontrada na pasta de origem.")
            return

        win = tk.Toplevel(self)
        win.title("Selecione a área de corte")
        win.geometry("800x600")
        win.minsize(700, 500)
        
        # Centralizar na tela
        win.transient(self)
        win.grab_set()

        main_frame = ttk.Frame(win, padding=8)
        main_frame.pack(fill="both", expand=True)

        # Frame para instruções
        instrucoes_frame = ttk.Frame(main_frame)
        instrucoes_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(instrucoes_frame, 
                 text="Desenhe um retângulo na imagem arrastando o mouse. A prévia será mostrada automaticamente.",
                 wraplength=600).pack(anchor="w")

        # Frame principal com imagem e prévia
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Frame da imagem original (esquerda)
        img_frame = ttk.LabelFrame(content_frame, text="Imagem Original", padding=8)
        img_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        canvas = tk.Canvas(img_frame, bg="#333", cursor="crosshair")
        canvas.pack(fill="both", expand=True)

        # Frame da prévia (direita)
        preview_frame = ttk.LabelFrame(content_frame, text="Prévia do Corte", padding=8)
        preview_frame.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        preview_canvas = tk.Canvas(preview_frame, bg="#222")
        preview_canvas.pack(fill="both", expand=True)
        
        preview_label = ttk.Label(preview_frame, text="Desenhe uma seleção para ver a prévia", 
                                 justify="center", foreground="#666")
        preview_label.pack(fill="both", expand=True)

        img = Image.open(self.first_image_path)
        iw, ih = img.size

        state = {
            "r": 1.0, "ox": 0, "oy": 0, "tkimg": None, "start": None, 
            "rect": None, "preview_tkimg": None, "current_selection": None
        }

        def fit_size(cw, ch, img_w, img_h):
            if cw <= 1 or ch <= 1:
                return 1, img_w, img_h, 0, 0
            r = min(cw / img_w, ch / img_h)
            nw, nh = int(img_w * r), int(img_h * r)
            ox = (cw - nw) // 2
            oy = (ch - nh) // 2
            return r, nw, nh, ox, oy

        def update_preview(selection_coords):
            if not selection_coords:
                preview_label.pack(fill="both", expand=True)
                preview_canvas.pack_forget()
                return
                
            l, t, r, b = selection_coords
            try:
                with Image.open(self.first_image_path) as img:
                    # Usar as coordenadas exatas da seleção
                    l2 = max(0, min(l, img.width))
                    t2 = max(0, min(t, img.height))
                    r2 = max(l2 + 1, min(r, img.width))
                    b2 = max(t2 + 1, min(b, img.height))
                    
                    if r2 - l2 <= 1 or b2 - t2 <= 1:
                        return
                        
                    preview = img.crop((l2, t2, r2, b2))
                    
                    # Calcular tamanho para caber no preview_frame
                    pw = preview_frame.winfo_width() - 20
                    ph = preview_frame.winfo_height() - 20
                    
                    if pw > 1 and ph > 1:
                        r_preview, nw, nh, ox, oy = fit_size(pw, ph, preview.width, preview.height)
                        preview_resized = preview.resize((nw, nh), Image.LANCZOS)
                        state["preview_tkimg"] = ImageTk.PhotoImage(preview_resized)
                        
                        preview_canvas.delete("all")
                        preview_canvas.create_image(ox, oy, anchor="nw", image=state["preview_tkimg"])
                        preview_label.pack_forget()
                        preview_canvas.pack(fill="both", expand=True)

            except Exception as e:
                print(f"Erro ao gerar prévia: {e}")

        def redraw():
            cw = canvas.winfo_width()
            ch = canvas.winfo_height()
            r, nw, nh, ox, oy = fit_size(cw, ch, iw, ih)
            view = img.resize((nw, nh), Image.LANCZOS)
            state["tkimg"] = ImageTk.PhotoImage(view)
            canvas.delete("all")
            canvas.create_image(ox, oy, anchor="nw", image=state["tkimg"])
            state["r"] = r
            state["ox"] = ox
            state["oy"] = oy
            
            # Redesenhar seleção existente
            if state["current_selection"]:
                l, t, r0, b0 = state["current_selection"]
                x1 = int(l * state["r"]) + state["ox"]
                y1 = int(t * state["r"]) + state["oy"]
                x2 = int(r0 * state["r"]) + state["ox"]
                y2 = int(b0 * state["r"]) + state["oy"]
                state["rect"] = canvas.create_rectangle(x1, y1, x2, y2, outline="#00FF88", width=2)
                update_preview(state["current_selection"])

        def to_img_coords(x, y):
            xi = int((x - state["ox"]) / state["r"])
            yi = int((y - state["oy"]) / state["r"])
            xi = max(0, min(iw - 1, xi))
            yi = max(0, min(ih - 1, yi))
            return xi, yi

        def on_press(e):
            state["start"] = (e.x, e.y)
            if state["rect"]:
                canvas.delete(state["rect"])
                state["rect"] = None
            state["current_selection"] = None
            preview_label.pack(fill="both", expand=True)
            preview_canvas.pack_forget()

        def on_drag(e):
            if not state["start"]:
                return
            x0, y0 = state["start"]
            if state["rect"]:
                canvas.coords(state["rect"], x0, y0, e.x, e.y)
            else:
                state["rect"] = canvas.create_rectangle(x0, y0, e.x, e.y, outline="#00FF88", width=2)

        def on_release(e):
            if not state["start"]:
                return
            x0, y0 = state["start"]
            x1, y1 = to_img_coords(x0, y0)
            x2, y2 = to_img_coords(e.x, e.y)
            l = min(x1, x2)
            t = min(y1, y2)
            r0 = max(x1, x2)
            b0 = max(y1, y2)
            
            if r0 <= l + 5 or b0 <= t + 5:
                messagebox.showerror("Erro", "Seleção muito pequena. Desenhe uma área maior.")
                if state["rect"]:
                    canvas.delete(state["rect"])
                    state["rect"] = None
                return
            
            # Salvar a seleção atual
            state["current_selection"] = (l, t, r0, b0)
            
            # Atualizar prévia
            update_preview(state["current_selection"])

        def do_confirm():
            if not state["current_selection"]:
                messagebox.showerror("Erro", "Desenhe uma seleção antes de confirmar.")
                return
            
            self.selection_box = state["current_selection"]
            l, t, r, b = self.selection_box
            self.lbl_sel_info.config(text=f"Área selecionada: left={l}, top={t}, right={r}, bottom={b} (largura={r-l}, altura={b-t})")
            win.destroy()

        def do_cancel():
            win.destroy()

        # Bind events
        canvas.bind("<Configure>", lambda e: redraw())
        canvas.bind("<ButtonPress-1>", on_press)
        canvas.bind("<B1-Motion>", on_drag)
        canvas.bind("<ButtonRelease-1>", on_release)

        # Footer com botões - ADICIONADO BOTÃO VOLTAR
        footer = ttk.Frame(main_frame, padding=(0, 8, 0, 0))
        footer.pack(fill="x")
        
        ttk.Button(footer, text="Voltar", command=do_cancel).pack(side="left")
        ttk.Button(footer, text="Limpar Seleção", command=lambda: [on_press(None), canvas.delete("all"), redraw()]).pack(side="left", padx=8)
        ttk.Button(footer, text="Confirmar", command=do_confirm).pack(side="right")

        # Se já existe uma seleção prévia, carregá-la
        if self.selection_box:
            state["current_selection"] = self.selection_box

        # Redesenhar inicialmente
        win.update()
        redraw()

    def start_processing(self):
        if not self.selection_box:
            messagebox.showerror("Erro", "Defina a seleção na 1ª imagem.")
            return
        self.btn_process.config(state="disabled")
        self.btn_open_dst.config(state="disabled")
        self._clear_log()
        threading.Thread(target=self._process_images, daemon=True).start()

    def _process_images(self):
        try:
            src = self.src_dir.get()
            dst = self.dst_dir.get()
            keep_tree = self.keep_tree.get()
            l, t, r, b = self.selection_box

            files = []
            for raiz, _, arquivos in os.walk(src):
                for nome in arquivos:
                    if nome.lower().endswith(IMAGE_EXTS):
                        files.append(os.path.join(raiz, nome))

            total = len(files)
            if total == 0:
                self._log("Nenhuma imagem encontrada.")
                self._done(False)
                return

            self._set_progress(0, f"Iniciando... 0 de {total}")

            processed = 0
            errors = 0

            for i, caminho in enumerate(files, start=1):
                try:
                    with Image.open(caminho) as img:
                        # Usar as coordenadas exatas da seleção para TODAS as imagens
                        w, h = img.size
                        l2 = max(0, min(l, w))
                        t2 = max(0, min(t, h))
                        r2 = max(l2 + 1, min(r, w))
                        b2 = max(t2 + 1, min(b, h))
                        
                        # Cortar exatamente na área selecionada
                        cortada = img.crop((l2, t2, r2, b2))

                        if keep_tree:
                            caminho_rel = os.path.relpath(caminho, src)
                            destino = os.path.join(dst, caminho_rel)
                        else:
                            destino = os.path.join(dst, os.path.basename(caminho))

                        os.makedirs(os.path.dirname(destino), exist_ok=True)
                        cortada.save(destino)
                        processed += 1
                        self._log(f"OK: {os.path.relpath(caminho, src)}")
                except Exception as e:
                    errors += 1
                    self._log(f"ERRO: {caminho} — {e}")

                pct = int((i / total) * 100)
                self._set_progress(pct, f"Processando... {i} de {total}")

            self._log(f"\nFinalizado. Sucesso: {processed}  Erros: {errors}")
            self._done(True)
        except Exception as e:
            self._log(f"Falha inesperada: {e}")
            self._done(False)

    def _set_progress(self, value, text):
        self.progress["value"] = value
        self.lbl_prog.config(text=text)
        self.update_idletasks()

    def _log(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _clear_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.progress["value"] = 0
        self.lbl_prog.config(text="Aguardando...")

    def _done(self, ok):
        self.btn_process.config(state="normal")
        self.btn_open_dst.config(state="normal" if ok else "disabled")
        if ok:
            messagebox.showinfo("Concluído", "Processamento finalizado.")
        else:
            messagebox.showwarning("Atenção", "Processamento concluído com avisos ou erros.")

    def open_dst(self):
        path = self.dst_dir.get()
        if path and os.path.isdir(path):
            try:
                os.startfile(path)
            except Exception:
                messagebox.showinfo("Abrir pasta", f"Caminho: {path}")

if __name__ == "__main__":
    app = CortadorApp()
    app.mainloop()

