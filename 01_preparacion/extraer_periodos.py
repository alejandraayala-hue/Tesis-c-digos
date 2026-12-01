import ctypes as c,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
lib=c.CDLL('libarchive.so.13');P=c.c_void_p
def fn(n,rt,*args):
 f=getattr(lib,n);f.restype=rt;f.argtypes=args;return f
new=fn('archive_read_new',P);sup=fn('archive_read_support_format_all',c.c_int,P);op=fn('archive_read_open_filename',c.c_int,P,c.c_char_p,c.c_size_t);nxt=fn('archive_read_next_header',c.c_int,P,c.POINTER(P));name=fn('archive_entry_pathname',c.c_char_p,P);read=fn('archive_read_data_into_fd',c.c_int,P,c.c_int);err=fn('archive_error_string',c.c_char_p,P);close=fn('archive_read_free',c.c_int,P)
def extract(y):
 a=new();sup(a);assert op(a,os.fsencode(f'upload/{y}.rar'),65536)==0
 d=Path('revision_meses')/str(y);d.mkdir(exist_ok=True)
 while True:
  e=P();status=nxt(a,c.byref(e))
  if status==1:break
  if status<0:raise RuntimeError(err(a))
  p=Path(os.fsdecode(name(e)).replace('\\','/'))
  print(y,p,flush=True)
  if p.suffix.lower()=='.csv':
   with (d/p.name).open('xb') as f:
    if read(a,f.fileno())<0:raise RuntimeError(err(a))
 close(a)
with ThreadPoolExecutor(2) as pool:list(pool.map(extract,[2023,2024]))
