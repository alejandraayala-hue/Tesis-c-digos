#include <algorithm>
#include <array>
#include <charconv>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
using LL=long long;
struct Linea {int item,codigo; LL q,precio,desc,venta; string barras;};
struct Factura {int dia,mes; LL total; vector<Linea> lineas; bool error=false;};
struct Suma {LL q=0,v=0,n=0; void agregar(LL cantidad,LL importe,bool nueva){q+=cantidad;v+=importe;n+=nueva;}};
enum {REG,IMP,CON,ACEP,LINEAS,ILEG,DESCUADRE,SIN_DET,CONFLICTO,DUP,PRECIO0,IMP0,NEG,DTO,NCONTROL};
const char *nombres[]={"registradas","importe_reg_cent","conciliadas","conciliado_cent","lineas","lectura","descuadre","sin_detalle","item_conflictivo","duplicadas","precio_cero","importe_cero","cantidad_negativa","con_descuento"};
int campos(string &s, array<string_view,20> &a){
 size_t pos=0;int n=0;
 while(n<20){size_t sig=s.find(',',pos);a[n++]=string_view(s).substr(pos,sig==string::npos?sig:sig-pos);if(sig==string::npos) return n;pos=sig+1;}
 return 0;
}
bool entero(string_view s,LL &v){auto p=from_chars(s.data(),s.data()+s.size(),v);return p.ec==errc() && p.ptr==s.data()+s.size();}
bool tomar(const array<string_view,20>& a,int n,int& i,int precision,LL& v){
 if(i>=n)return false;
 LL base; if(!entero(a[i],base))return false;
 const bool negativo=a[i].size() && a[i][0]=='-';
 const auto t=a[i++];LL dec;
 if(i<n && int(a[i].size())==precision && entero(a[i],dec) && dec>=0){
  ++i; v=base*(precision==4?10000:100)+(negativo?-dec:dec);return true;
 }
 if(t=="0"){v=0;return true;}return false;
}
// Los cuatro campos decimales comparten separador con las columnas. Una rama
// sólo es válida si consume toda la fila y respeta la precisión de cada campo.
void decodificar(const array<string_view,20>& a, int n, int i, int campo,
                 array<LL,4>& v, array<LL,4>& salida, int &soluciones){
 if(campo==4){if(i==n){if(soluciones==0||salida!=v)++soluciones;salida=v;}return;}
 if(i>=n || (n-i)>2*(4-campo) || (n-i)<4-campo)return;
 const int precision=campo==0?4:2;LL parte,decimal;
 if(!entero(a[i],parte))return;
 if(i+1<n && int(a[i+1].size())==precision && entero(a[i+1],decimal) && decimal>=0){
  v[campo]=parte*(precision==4?10000:100)+(a[i][0]=='-'?-decimal:decimal);
  decodificar(a,n,i+2,campo+1,v,salida,soluciones);
 }
 if(a[i]=="0"){v[campo]=0;decodificar(a,n,i+1,campo+1,v,salida,soluciones);}
}
bool detalle(const array<string_view,20>& a,int n,LL& q,LL& p,LL& d,LL& v){
 array<LL,4> tmp{},res{};int soluciones=0;
 decodificar(a,n,4,0,tmp,res,soluciones);
 if(soluciones!=1)return false;
 q=res[0];p=res[1];d=res[2];v=res[3];return true;
}
long long agrupar(int periodo,int codigo){return (LL(periodo)<<32) | unsigned(codigo);}
void guardar(const filesystem::path &p,const unordered_map<LL,Suma>&m){
 ofstream f(p); f<<"periodo\tcodigo\tcantidad_10000\timporte_cent\ttickets\n";
 for(const auto &[k,a]:m)f<<(k>>32)<<'\t'<<int(k)<<'\t'<<a.q<<'\t'<<a.v<<'\t'<<a.n<<'\n';
}
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 if(argc!=4)throw runtime_error("Uso: conciliar año directorio departamento.tsv");
 const int anio=stoi(argv[1]);filesystem::path dir=argv[2];string s;
 ifstream dic(argv[3]);int codigo,grupo;unordered_map<int,int> grupos;
 while(dic>>codigo>>grupo)grupos[codigo]=grupo;
 unordered_map<string,Factura> facturas;facturas.reserve(1250000);
 unordered_map<string,int> huerfanas; int modo=0;
 LL leidas=0,malas=0;
 unordered_map<string,pair<int,int>> fechas;
 while(getline(cin,s)){
  if(!s.empty()&&s.back()=='\r')s.pop_back();
  if(s=="@CAB"){modo=1;continue;}if(s=="@DET"){modo=2;continue;}
  if(s.empty() || s.rfind("id_factura,",0)==0)continue;
  array<string_view,20>a;int n=campos(s,a);
  if(!n)throw runtime_error("Cantidad de campos fuera de rango");
  string id(a[0]);
  if(modo==1){
   string fecha(a[1]);auto it=fechas.find(fecha);
   if(it==fechas.end()){
    bool iso=fecha.at(4)=='-';
    int y=stoi(fecha.substr(iso?0:6,4)),m=stoi(fecha.substr(iso?5:3,2)),d=stoi(fecha.substr(iso?8:0,2));
    if(y!=anio)throw runtime_error("Fecha fuera del archivo anual");
    tm t{};t.tm_year=y-1900;t.tm_mon=m-1;t.tm_mday=d;
    it=fechas.emplace(fecha,make_pair(int(timegm(&t)/86400)-17896,(y-2019)*12+m-1)).first;
   }
   int i=5;LL importe;if(!tomar(a,n-1,i,2,importe)||i!=n-1)throw runtime_error("Importe de cabecera ilegible");
   if(!facturas.emplace(id,Factura{it->second.first,it->second.second,importe,{}}).second)throw runtime_error("Cabecera repetida");
  }else if(modo==2){
   ++leidas;auto it=facturas.find(id);if(it==facturas.end()){++huerfanas[id];continue;}
   LL item,cod,q,p,d,v;
   if(n<8 || !entero(a[1],item) || !entero(a[2],cod) || !detalle(a,n,q,p,d,v)){
    it->second.error=true;++malas;continue;
   }
   it->second.lineas.push_back({int(item),int(cod),q,p,d,v,string(a[3])});
  }
 }
 map<int,array<LL,NCONTROL>> control;
 unordered_map<LL,Suma> semanal,mensual,diario;
 ofstream baskets(dir/"cestas.txt");ofstream claves(dir/"claves.txt");ofstream orf(dir/"huerfanas.tsv");
 for(const auto &[id,n]:huerfanas)orf<<id<<'\t'<<n<<'\n';
 for(auto &[id,f]:facturas){
  claves<<id<<'\n';auto &c=control[f.mes];++c[REG];c[IMP]+=f.total;
  if(f.error){++c[ILEG];continue;}if(f.lineas.empty()){++c[SIN_DET];continue;}
  auto &ls=f.lineas;sort(ls.begin(),ls.end(),[](auto &a,auto &b){return a.item<b.item;});
  LL v=0;bool conflicto=false;
  for(size_t i=0;i<ls.size();++i){
   const auto &l=ls[i];
   if(i&&ls[i-1].item==l.item){const auto &p=ls[i-1];
    if(tie(l.codigo,l.q,l.precio,l.desc,l.venta,l.barras)!=tie(p.codigo,p.q,p.precio,p.desc,p.venta,p.barras))conflicto=true;
    else ++c[DUP];continue;
   }v+=l.venta;
  }
  if(conflicto){++c[CONFLICTO];continue;}if(v!=f.total){++c[DESCUADRE];continue;}
  ++c[CON];c[ACEP]+=v;
  ls.erase(unique(ls.begin(),ls.end(),[](auto&a,auto&b){return a.item==b.item;}),ls.end());
  sort(ls.begin(),ls.end(),[](auto &a,auto &b){return a.codigo<b.codigo;});int anterior=-1;
  for(const auto &l:ls){
   ++c[LINEAS];c[PRECIO0]+=l.precio==0;c[IMP0]+=l.venta==0;c[NEG]+=l.q<0;c[DTO]+=l.desc!=0;
   bool nuevo=anterior!=l.codigo;if(nuevo)baskets<<l.codigo<<' ';anterior=l.codigo;
   semanal[agrupar(f.dia/7,l.codigo)].agregar(l.q,l.venta,nuevo);
   mensual[agrupar(f.mes,l.codigo)].agregar(l.q,l.venta,nuevo);
   const auto g=grupos.find(l.codigo);int dep=l.codigo==0?-2:(g==grupos.end()?-1:g->second);
   diario[agrupar(f.dia,dep)].agregar(l.q,l.venta,nuevo);
  }
  baskets<<'\n';
 }
 guardar(dir/"semanal.tsv",semanal);guardar(dir/"mensual.tsv",mensual);guardar(dir/"diario.tsv",diario);
 ofstream c(dir/"control.tsv");c<<"mes";for(auto nombre:nombres)c<<'\t'<<nombre;c<<'\n';
 for(auto &[m,cuenta]:control){c<<m;for(auto x:cuenta)c<<'\t'<<x;c<<'\n';}
 ofstream r(dir/"lectura.tsv");r<<"lineas_leidas\tlineas_ilegibles_con_cabecera\n"<<leidas<<'\t'<<malas<<'\n';
}
