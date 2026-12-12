
#include<algorithm>                   
#include<bitset>                  
#include<cmath>                    
#include<complex>            
#include<deque>                     
#include<fstream>                           
#include<functional>                  
#include<iomanip>                                  
#include<iostream>           
#include<iterator>                           
#include<map>                    
#include<numeric>                                    
#include<queue>              
#include<set>               
#include<stack>               
#include<string>             
#include<unordered_map>                      
#include<unordered_set>                      
#include<utility>             
#include<vector>               

    
using namespace std;
typedef long long ll;
typedef unsigned long long ull;
typedef long double ld;
typedef map<string, int> msi;
typedef map<string, ll> msll;
typedef pair<int, int> pii;
typedef pair<ll, ll> pllll;
typedef vector<int> vi;
typedef vector<ll> vll;
typedef vector<string> vs;
typedef vector<bool> vb;
typedef vector<vector<int>> vvi;
typedef vector<vector<ll>> vvll;
typedef vector<vector<string>> vvs;
typedef vector<vector<bool>> vvb;

    
const ll MOD = 1000000007;
const ll INF = 1000000000000000000;

     
#define rep(i,n) for(int i=0;i<n;i++)
#define reps(i,s,e) for(int i=s;i<e;i++)
#define repse(i,s,e) for(int i=s;i<=e;i++)
#define rrep(i,n) for(int i=n-1;i>=0;i--)
#define all(x) (x).begin(),(x).end()
#define rall(x) (x).rbegin(),(x).rend()
#define in1(x1) cin >> x1
#define in2(x1, x2) cin >> x1 >> x2
#define in3(x1, x2, x3) cin >> x1 >> x2 >> x3
#define inN(x, N) rep(i, N) in1(x[i])
#define outl(x) cout << x << endl
#define out2l(x, y) cout << x << " " << y << endl 

        
template<class T> inline bool chmax(T& a, T b) { if (a < b) { a = b; return true; } return false; }
template<class T> inline bool chmin(T& a, T b) { if (a > b) { a = b; return true; } return false; }

int main()
{
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

                  
                                    
                                 

    int N, M;
    in2(N, M);

    vi P(M), Y(M);
    rep(i, M) in2(P[i], Y[i]);

    vvi X(N + 1);
    rep(i, M) X[P[i]].push_back(Y[i]);

    rep(i, N + 1) sort(all(X[i]));

    rep(i, M)
    {
        auto itr = lower_bound(all(X[P[i]]), Y[i]);

        int num = distance(X[P[i]].begin(), itr) + 1;

        cout << std::setw(6) << std::setfill('0') << P[i];
        cout << std::setw(6) << std::setfill('0') << num << endl;
    }

    return 0;
}
