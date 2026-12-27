import subprocess,time
for u in('https://www.15774129.go.kr/','https://15774129.go.kr/','http://www.15774129.go.kr/','https://www.busan.go.kr/','https://www.mohw.go.kr/'):
    r=subprocess.run(['curl','-sS','-o','/dev/null','-m','25','-w','%{http_code} ip=%{remote_ip} dns=%{time_namelookup} conn=%{time_connect} tls=%{time_appconnect} total=%{time_total}',u],capture_output=True,text=True); print(u,r.stdout,r.stderr.strip(),flush=True)
