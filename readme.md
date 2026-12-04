use console command 
sudo service postgresql start
"sudo su - postgres" to start postgres in codespaces

               ┌─ linear     → S
               ├─ power      → S²
magnitude S ───┼─ dB         → amplitude_to_db(S)
               ├─ log        → log(1 + γ·S)
               └─ power-law  → S^p