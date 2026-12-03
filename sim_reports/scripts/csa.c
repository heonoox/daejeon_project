// 시각표 기반 최단 도착 경로 (Connection Scan Algorithm)
// 입력: conns.txt (dep arr from to trip, dep 오름차순), foot.txt (a b sec), queries.txt
// 출력: qid best_arrival legs...   leg = R:trip:enterConn:exitConn | W:fromStop:toStop | S:srcStop
// gcc -O2 -o csa csa.c
#include <stdio.h>
#include <stdlib.h>
#define INF 1e18
typedef struct { double dep, arr; int from, to, trip; } Conn;
static Conn *C; static int NC, NS, NT;
static int *fh, *fn, *fto; static double *fw;     // footpath adjacency (linked lists)
static double *R; static int *ver, *Jt, *Ja, *Jb;  // ready time, version, journey kind/a/b per stop
static int *Tenter, *tver; static double *eg; static int *egver;
int main(int argc, char **argv) {
    double CHG = argc > 1 ? atof(argv[1]) : 120;     // 갈아타기 최소 시간(초)
    FILE *f = fopen("conns.txt", "r"); fscanf(f, "%d %d %d", &NC, &NS, &NT);
    C = malloc(sizeof(Conn) * NC);
    for (int i = 0; i < NC; i++) fscanf(f, "%lf %lf %d %d %d", &C[i].dep, &C[i].arr, &C[i].from, &C[i].to, &C[i].trip);
    fclose(f);
    int NF; f = fopen("foot.txt", "r"); fscanf(f, "%d", &NF);
    fh = malloc(sizeof(int) * NS); for (int i = 0; i < NS; i++) fh[i] = -1;
    fn = malloc(sizeof(int) * NF); fto = malloc(sizeof(int) * NF); fw = malloc(sizeof(double) * NF);
    for (int i = 0; i < NF; i++) { int a; fscanf(f, "%d %d %lf", &a, &fto[i], &fw[i]); fn[i] = fh[a]; fh[a] = i; }
    fclose(f);
    R = malloc(sizeof(double) * NS); ver = calloc(NS, sizeof(int)); Jt = malloc(sizeof(int) * NS); Ja = malloc(sizeof(int) * NS); Jb = malloc(sizeof(int) * NS);
    eg = malloc(sizeof(double) * NS); egver = calloc(NS, sizeof(int));
    Tenter = malloc(sizeof(int) * NT); tver = calloc(NT, sizeof(int));
    f = fopen("queries.txt", "r"); FILE *o = fopen("answers.txt", "w");
    int qid, v = 0; double dep;
    while (fscanf(f, "%d %lf", &qid, &dep) == 2) {
        v++;
        int ns; fscanf(f, "%d", &ns);
        for (int i = 0; i < ns; i++) { int s; double t; fscanf(f, "%d %lf", &s, &t);
            if (ver[s] != v || dep + t < R[s]) { ver[s] = v; R[s] = dep + t; Jt[s] = 0; Ja[s] = s; } }
        int nd; fscanf(f, "%d", &nd);
        for (int i = 0; i < nd; i++) { int s; double t; fscanf(f, "%d %lf", &s, &t); egver[s] = v; eg[s] = t; }
        double best = INF; int bestC = -1, bestE = -1;
        int lo = 0, hi = NC;
        while (lo < hi) { int m = (lo + hi) / 2; if (C[m].dep < dep) lo = m + 1; else hi = m; }
        for (int i = lo; i < NC; i++) {
            Conn *c = &C[i];
            if (c->dep > best) break;
            int boarded = tver[c->trip] == v;
            if (!boarded && ver[c->from] == v && R[c->from] <= c->dep) { tver[c->trip] = v; Tenter[c->trip] = i; boarded = 1; }
            if (!boarded) continue;
            if (egver[c->to] == v && c->arr + eg[c->to] < best) { best = c->arr + eg[c->to]; bestC = i; bestE = Tenter[c->trip]; }
            double rd = c->arr + CHG;
            if (ver[c->to] != v || rd < R[c->to]) {
                ver[c->to] = v; R[c->to] = rd; Jt[c->to] = 1; Ja[c->to] = Tenter[c->trip]; Jb[c->to] = i;
                for (int k = fh[c->to]; k >= 0; k = fn[k]) {
                    int w = fto[k]; double t = c->arr + fw[k];
                    if (ver[w] != v || t < R[w]) { ver[w] = v; R[w] = t; Jt[w] = 2; Ja[w] = c->to; }
                }
            }
        }
        fprintf(o, "%d %.0f", qid, best >= INF ? -1.0 : best);
        if (bestC >= 0) {   // 뒤에서부터 경로 복원
            int e = bestE, x = bestC;
            for (int guard = 0; guard < 20; guard++) {
                fprintf(o, " R:%d:%d:%d", C[e].trip, e, x);
                int u = C[e].from;
                for (int g2 = 0; Jt[u] == 2 && g2 < 5; g2++) { fprintf(o, " W:%d:%d", Ja[u], u); u = Ja[u]; }
                if (Jt[u] == 0) { fprintf(o, " S:%d", Ja[u]); break; }
                e = Ja[u]; x = Jb[u];
            }
        }
        fputc('\n', o);
    }
    fclose(o); return 0;
}
