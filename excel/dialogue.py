def choose(app, selected, method):
    import tkinter as tk
    from tkinter import ttk, messagebox
    from analyses import groups, titles
    root = tk.Tk()
    root.title("LibreStats   |   Excel alpha 6.9")
    root.attributes('-topmost', True)
    root.resizable(False,False)
    box = ttk.Frame(root,padding=18)
    box.pack()
    ttk.Label(box,text=titles[method],foreground='#17465c',font=('Segoe UI',15,'bold')).pack(anchor='w')
    label = tk.StringVar()
    def set_range(r):
        nonlocal selected
        label.set(f"{r.sheet.book.name}   /   {r.sheet.name}   {r.address}")
        selected = r
    set_range(selected)
    ttk.Label(box,textvariable=label,wraplength=390).pack(anchor='w',pady=8)
    def pick():
        try:
            set_range(app.selection)
        except Exception:
            messagebox.showwarning('LibreStats','Choisissez des cellules dans Excel.',parent=root)
    ttk.Button(box,text='Utiliser la sélection actuelle dans Excel',command=pick).pack(fill='x')
    ttk.Label(box,text="Sélectionnez à la souris puis cliquez ci-dessus. Incluez les titres.").pack(pady=5)
    ids = tk.BooleanVar(value=True)
    scale = tk.BooleanVar(value=True)
    ttk.Checkbutton(box,text='Première colonne = identifiants',variable=ids).pack(anchor='w')
    def field(title,initial):
        row = ttk.Frame(box)
        row.pack(fill='x',pady=5)
        ttk.Label(row,text=title).pack(side='left')
        entry = ttk.Entry(row,width=10)
        entry.insert(0,initial)
        entry.pack(side='right')
        return entry
    from advanced import hints, scaled
    if method in hints:
        ttk.Label(box,text=hints[method],wraplength=390).pack(anchor='w')
    split = method in ('FAMD','MFA')
    if split:
        count = field('Colonnes numériques au début' if method=='FAMD' else 'Colonnes du premier groupe','1')
    cluster = method in groups['Classification']
    if cluster or method=='ACP' or method in scaled:
        ttk.Checkbutton(box,text='Centrer et réduire les variables',variable=scale).pack(anchor='w')
    if cluster:
        count = field('Minimum de points' if method=='DBSCAN' else 'Nombre de classes','3')
    if method=='DBSCAN':
        ref=field('Rayon ε','0,5')
    if method in groups['Tests']:
        threshold = field('Seuil α','0,05')
    if method in ('student1','binomial'):
        ref = field('Valeur de référence','0' if method=='student1' else '0,5')
    if method in groups['Regression']:
        ttk.Label(box,text='Placez la réponse Y dans la dernière colonne.').pack()
    result = []
    def accept():
        try:
            k = int(count.get()) if cluster or split else 3
            alpha = float(threshold.get().replace(',','.')) if method in groups['Tests'] else .05
            mu = float(ref.get().replace(',','.')) if method in ('student1','binomial','DBSCAN') else 0
            if split and not 1<=k<selected.columns.count-int(ids.get()):
                messagebox.showerror('LibreStats','Choisissez deux groupes non vides.',parent=root)
                return
            if not 0<alpha<1 or (cluster and not 2<=k<selected.rows.count-1):
                raise ValueError
        except ValueError:
            messagebox.showerror('LibreStats','Vérifiez les paramètres. Il faut moins de classes que d’individus et un seuil entre 0 et 1.',parent=root)
            return
        result.extend([selected,k,ids.get(),scale.get(),alpha,mu])
        root.destroy()
    bar = ttk.Frame(box)
    bar.pack(fill='x',pady=(15,0))
    ttk.Button(bar,text="Calculer",command=accept).pack(side='right')
    ttk.Button(bar,text="Annuler",command=root.destroy).pack(side='left')
    root.bind('<Return>',lambda e:accept())
    root.bind('<Escape>',lambda e:root.destroy())
    root.mainloop()
    return result
