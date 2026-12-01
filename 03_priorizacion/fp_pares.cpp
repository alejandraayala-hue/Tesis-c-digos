#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
struct Nodo { int padre, articulo, cuenta; };
uint64_t clave(int a,int b){return (uint64_t(uint32_t(a))<<32)|uint32_t(b);}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 ifstream maestro(argv[2]);unordered_map<int,int> freq;
 for(int c;maestro>>c;)freq[c]=0;
 ifstream f(argv[1]);string linea;int n=0;
 while(getline(f,linea)){++n;istringstream s(linea);for(int c;s>>c;)if(freq.count(c))++freq[c];}
 if(n==0)return 3;
 int minimo=(n+1999)/2000;
 f.clear();f.seekg(0);
 vector<Nodo> arbol{{-1,-1,0}};unordered_map<uint64_t,int> hijos;
 while(getline(f,linea)){
  vector<int> cesta;istringstream s(linea);
  for(int c;s>>c;)if(freq.count(c)&&freq[c]>=minimo)cesta.push_back(c);
  sort(cesta.begin(),cesta.end(),[&](int a,int b){return freq.at(a)!=freq.at(b)?freq.at(a)>freq.at(b):a<b;});
  int padre=0;
  for(int c:cesta){
   auto [it,nuevo]=hijos.try_emplace(clave(padre,c),arbol.size());
   if(nuevo)arbol.push_back({padre,c,0});
   padre=it->second;++arbol[padre].cuenta;
  }
 }
 // Para patrones de longitud dos, cada ancestro aporta la multiplicidad del camino condicional.
 unordered_map<uint64_t,int> pares;
 for(const auto& nodo:arbol){
  for(int j=nodo.padre;j>0;j=arbol[j].padre)pares[clave(arbol[j].articulo,nodo.articulo)]+=nodo.cuenta;
 }
 ofstream salida(argv[3]);salida<<"X,Y,juntos,freq_X,freq_Y,tickets\n";
 for(auto [k,v]:pares){
  if(v<minimo)continue;
  int a=k>>32,b=uint32_t(k);
  for(int i=0;i<2;++i){
   if(10LL*v>=freq[a] && 2LL*v*n>=3LL*freq[a]*freq[b])
    salida<<a<<','<<b<<','<<v<<','<<freq[a]<<','<<freq[b]<<','<<n<<'\n';
   swap(a,b);
  }
 }
 cout<<n<<" tickets, soporte minimo "<<minimo<<'\n';
}
