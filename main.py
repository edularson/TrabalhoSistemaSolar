import subprocess
import sys
import os
import time


ARQUIVO_TRANSICAO = "transicao.txt"
ARQUIVO_SAVE = "save.json"
ARQUIVO_RESULTADO = "resultado_fase.txt"


def resetar_sessao():
   print("--- Limpando dados da sessão anterior ---")
   if os.path.exists(ARQUIVO_SAVE):
       os.remove(ARQUIVO_SAVE)
   if os.path.exists(ARQUIVO_RESULTADO):
       os.remove(ARQUIVO_RESULTADO)


resetar_sessao()


def ler_proxima_etapa():
   if os.path.exists(ARQUIVO_TRANSICAO):
       with open(ARQUIVO_TRANSICAO, "r") as f:
           return f.read().strip()
   return "menu" 


def limpar_transicao():
   pass


with open(ARQUIVO_TRANSICAO, "w") as f:
   f.write("menu")


print("--- INICIANDO GERENCIADOR JORNADA SOLAR ---")


while True:
   etapa = ler_proxima_etapa()
  
   script = ""
   if etapa == "menu":
       script = "inicio.py"
   elif etapa == "lobby":
       script = "jornada_solar.py"
   elif etapa == "sair":
       print("Saindo do jogo...")
       break
   else:
       script = f"{etapa}.py"


   print(f"\n[GERENCIADOR] Abrindo: {script}")
  
   if os.path.exists(script):
       subprocess.call([sys.executable, script])
   else:
       print(f"ERRO: Arquivo {script} não encontrado!")
       time.sleep(2) 
       with open(ARQUIVO_TRANSICAO, "w") as f:
           f.write("lobby")
