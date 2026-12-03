// 시각표 기반 경로 선택 (Connection Scan, 탑승 횟수별 최단 도착)
//  탑승 횟수 k(1..K)마다 가장 빠른 도착을 구하고, (도착 시각 + 환승 벌점 x (k-1))이 가장 작은 경로를 고름
// 입력: conns.txt (dep arr from to trip, dep 오름차순), foot.txt (a b sec), queries.txt
// 출력(answers.txt): qid 도착시각 탑승횟수 legs...   leg = R:trip:enterConn:exitConn | W:fromStop:toStop | S:srcStop (뒤에서부터)
// 사용: csa <갈아타기 최소시간 초> <환승 벌점 초>      gcc -O2 -o csa csa.c
#include <stdio.h>
#include <stdlib.h>
#define INF 1e18
#define K 4
typedef struct { double dep, arr; int from, to, trip; } Conn;
static Conn *C; static int NC, NS, NT;
static int *fh, *fn, *fto; static double *fw;
static double *R[K + 1]; static int *ver[K + 1], *Jt[K + 1], *Ja[K + 1], *Jb[K + 1];   // 단계(탑승 횟수)별 준비시각·경로
static int *Tenter, *Tlev, *tver; static double *eg; static int *egver;
int main(int argc, char **argv) {
    double CHG = argc > 1 ? atof(argv[1]) : 120, PEN = argc > 2 ? atof(argv[2]) : 600;
    FILE *f = fopen("conns.txt", "r"); fscanf(f, "%d %d %d", &NC, &NS, &NT);
    C = malloc(sizeof(Conn) * NC);
    for (int i = 0; i < NC; i++) fscanf(f, "%lf %lf %d %d %d", &C[i].dep, &C[i].arr, &C[i].from, &C[i].to, &C[i].trip);
    fclose(f);
    int NF; f = fopen("foot.txt", "r"); fscanf(f, "%d", &NF);
    fh = malloc(sizeof(int) * NS); for (int i = 0; i < NS; i++) fh[i] = -1;
    fn = malloc(sizeof(int) * NF); fto = malloc(sizeof(int) * NF); fw = malloc(sizeof(double) * NF);
    for (int i = 0; i < NF; i++) { int a; fscanf(f, "%d %d %lf", &a, &fto[i], &fw[i]); fn[i] = fh[a]; fh[a] = i; }
    fclose(f);
    for (int k = 0; k <= K; k++) { R[k] = malloc(sizeof(double) * NS); ver[k] = calloc(NS, sizeof(int)); Jt[k] = malloc(sizeof(int) * NS); Ja[k] = malloc(sizeof(int) * NS); Jb[k] = malloc(sizeof(int) * NS); }
    eg = malloc(sizeof(double) * NS); egver = calloc(NS, sizeof(int));
    Tenter = malloc(sizeof(int) * NT); Tlev = malloc(sizeof(int) * NT); tver = calloc(NT, sizeof(int));
    f = fopen("queries.txt", "r"); FILE *o = fopen("answers.txt", "w");
    int qid, v = 0; double dep;
#define GET(k, s) (ver[k][s] == v ? R[k][s] : INF)
    while (fscanf(f, "%d %lf", &qid, &dep) == 2) {
        v++;
        int ns; fscanf(f, "%d", &ns);
        for (int i = 0; i < ns; i++) { int s; double t; fscanf(f, "%d %lf", &s, &t);
            if (dep + t < GET(0, s)) { ver[0][s] = v; R[0][s] = dep + t; Jt[0][s] = 0; Ja[0][s] = s; } }
        int nd; fscanf(f, "%d", &nd);
        for (int i = 0; i < nd; i++) { int s; double t; fscanf(f, "%d %lf", &s, &t); egver[s] = v; eg[s] = t; }
        double bk[K + 1]; int bC[K + 1], bE[K + 1]; for (int k = 0; k <= K; k++) { bk[k] = INF; bC[k] = -1; }
        double bestcost = INF;
        int lo = 0, hi = NC;
        while (lo < hi) { int m = (lo + hi) / 2; if (C[m].dep < dep) lo = m + 1; else hi = m; }
        for (int i = lo; i < NC; i++) {
            Conn *c = &C[i];
            if (c->dep > bestcost) break;
            int lev = -1;   // 이 연결에서 탈 수 있는 가장 적은 탑승 횟수
            for (int k = 0; k < K; k++) if (GET(k, c->from) <= c->dep) { lev = k + 1; break; }
            if (tver[c->trip] != v) { if (lev < 0) continue; tver[c->trip] = v; Tenter[c->trip] = i; Tlev[c->trip] = lev; }
            else if (lev > 0 && lev < Tlev[c->trip]) { Tenter[c->trip] = i; Tlev[c->trip] = lev; }
            int L = Tlev[c->trip], e = Tenter[c->trip];
            if (egver[c->to] == v) {
                double a = c->arr + eg[c->to];
                if (a < bk[L]) { bk[L] = a; bC[L] = i; bE[L] = e; if (a + PEN * (L - 1) < bestcost) bestcost = a + PEN * (L - 1); }
            }
            double rd = c->arr + CHG;
            if (L < K && rd < GET(L, c->to)) {
                ver[L][c->to] = v; R[L][c->to] = rd; Jt[L][c->to] = 1; Ja[L][c->to] = e; Jb[L][c->to] = i;
                for (int q = fh[c->to]; q >= 0; q = fn[q]) {
                    int w = fto[q]; double t = c->arr + fw[q];
                    if (t < GET(L, w)) { ver[L][w] = v; R[L][w] = t; Jt[L][w] = 2; Ja[L][w] = c->to; }
                }
            }
        }
        int best = -1; double bc = INF;
        for (int k = 1; k <= K; k++) if (bC[k] >= 0 && bk[k] + PEN * (k - 1) < bc) { bc = bk[k] + PEN * (k - 1); best = k; }
        if (best < 0) { fprintf(o, "%d -1\n", qid); continue; }
        fprintf(o, "%d %.0f %d", qid, bk[best], best);
        int e = bE[best], x = bC[best], lvl = best;
        for (int guard = 0; guard < K + 2; guard++) {   // 뒤에서부터 경로 복원
            fprintf(o, " R:%d:%d:%d", C[e].trip, e, x);
            int u = C[e].from; lvl--;
            for (int g2 = 0; lvl > 0 && Jt[lvl][u] == 2 && g2 < 5; g2++) { fprintf(o, " W:%d:%d", Ja[lvl][u], u); u = Ja[lvl][u]; }
            if (lvl == 0) { fprintf(o, " S:%d", Ja[0][u]); break; }
            e = Ja[lvl][u]; x = Jb[lvl][u];
        }
        fputc('\n', o);
    }
    fclose(o); return 0;
}
