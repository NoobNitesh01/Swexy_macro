import tkinter as tk
from tkinter import ttk
import threading, time
from pynput import mouse, keyboard

BG="#191919"; PURPLE="#a000ff"; FG="#eeeeee"

class App:
    def __init__(self, root):
        self.root=root
        root.title("Swexy Macro")
        root.geometry("340x238")
        root.resizable(False,False)
        root.configure(bg=BG)
        self.mc=mouse.Controller()
        self.on=False
        self.stop=threading.Event()
        self.left=tk.BooleanVar(value=True)
        self.right=tk.BooleanVar(value=False)
        self.cps=tk.DoubleVar(value=13)
        self.key=None
        self.capture=False
        style=ttk.Style()
        style.theme_use("clam")
        style.configure("TCheckbutton",background=BG,foreground=FG,font=("Segoe UI",8))
        style.map("TCheckbutton",background=[("active",BG)],foreground=[("active",FG)])
        tabs=tk.Frame(root,bg=BG); tabs.pack(fill="x",padx=6,pady=5)
        for t in ("auto clicker","utility","misc"):
            tk.Label(tabs,text=t,bg=PURPLE,fg="white",font=("Segoe UI",8),pady=4).pack(side="left",expand=True,fill="x",padx=2)
        body=tk.Frame(root,bg=BG); body.pack(fill="both",expand=True,padx=9)
        ttk.Checkbutton(body,text="auto clicker (left click)",variable=self.left).pack(anchor="w")
        ttk.Checkbutton(body,text="right clicker",variable=self.right).pack(anchor="w")
        row=tk.Frame(body,bg=BG); row.pack(fill="x",pady=5)
        tk.Label(row,text="CPS",bg=BG,fg=FG).pack(side="left")
        ttk.Scale(row,from_=1,to=20,variable=self.cps).pack(side="left",fill="x",expand=True,padx=8)
        self.status=tk.Label(row,text="OFF",bg=BG,fg="#ff7777"); self.status.pack(side="right")
        kr=tk.Frame(body,bg=BG); kr.pack(fill="x",pady=5)
        tk.Label(kr,text="toggle key:",bg=BG,fg=FG).pack(side="left")
        self.key_label=tk.Label(kr,text="not set",bg="#333333",fg=FG,width=9); self.key_label.pack(side="left",padx=5)
        tk.Button(kr,text="SET",command=self.set_key,bg=PURPLE,fg="white",relief="flat").pack(side="left")
        tk.Button(body,text="START / STOP",command=self.toggle,bg=PURPLE,fg="white",relief="flat").pack(fill="x",pady=4)
        self.listener=keyboard.Listener(on_press=self.key_press); self.listener.start()
        self.workers=[]
        root.protocol("WM_DELETE_WINDOW",self.close)
    def set_key(self):
        self.capture=True; self.key_label.config(text="press key")
    def key_press(self,key):
        # Ignore ESC so it cannot be captured as the macro toggle key.
        if key == keyboard.Key.esc:
            return
        if self.capture:
            self.key=key; self.capture=False
            name=getattr(key,"char",None) or str(key).replace("Key.","")
            self.root.after(0,lambda:self.key_label.config(text=name.upper()))
        elif self.key is not None and key==self.key:
            self.root.after(0,self.toggle)
    def toggle(self):
        self.on=not self.on
        if self.on:
            self.stop.clear(); self.status.config(text="ON",fg="#70ee8a")
            for button,var in ((mouse.Button.left,self.left),(mouse.Button.right,self.right)):
                th=threading.Thread(target=self.loop,args=(button,var),daemon=True); th.start()
        else:
            self.stop.set(); self.status.config(text="OFF",fg="#ff7777")
    def loop(self,button,var):
        while not self.stop.is_set():
            if self.on and var.get():
                try: self.mc.click(button)
                except Exception: pass
                time.sleep(1/max(1,min(20,self.cps.get())))
            else: time.sleep(.04)
    def close(self):
        self.on=False; self.stop.set()
        try: self.listener.stop()
        except Exception: pass
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
