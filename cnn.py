"""cnn.py - CNN 1D en PyTorch para clasificar latidos (N, S, V, F) + metricas.
Opcion n_rr=5: ademas de la forma del latido, la red recibe 5 rasgos de intervalo RR (ver ecgproc.rr_features)."""
import numpy as np, torch, torch.nn as nn
from sklearn.metrics import confusion_matrix, f1_score, recall_score, precision_score, balanced_accuracy_score

def zscore(X):
    """Normalizacion POR LATIDO (media 0, desviacion 1). Se hace en el receptor, tras decodificar."""
    X = np.asarray(X, np.float32)
    return (X - X.mean(1, keepdims=True)) / (X.std(1, keepdims=True) + 1e-6)

class ECGCNN(nn.Module):
    def __init__(self, n_in=200, n_classes=4, p=0.3, n_rr=0):
        super().__init__()
        def blk(ci, co, k):
            return nn.Sequential(nn.Conv1d(ci, co, k, padding=k // 2), nn.BatchNorm1d(co), nn.ReLU(), nn.MaxPool1d(2))
        self.features = nn.Sequential(blk(1, 16, 7), blk(16, 32, 5), blk(32, 64, 3))
        with torch.no_grad():
            nf = self.features(torch.zeros(1, 1, n_in)).numel()
        self.n_rr = n_rr
        self.flat = nn.Flatten()
        if n_rr:
            self.rr_net = nn.Sequential(nn.Linear(n_rr, 16), nn.ReLU())
            self.register_buffer("rr_mu", torch.zeros(n_rr)); self.register_buffer("rr_sd", torch.ones(n_rr))
        self.head = nn.Sequential(nn.Dropout(p), nn.Linear(nf + (16 if n_rr else 0), 64), nn.ReLU(), nn.Dropout(p), nn.Linear(64, n_classes))
    def forward(self, x, rr=None):
        z = self.flat(self.features(x))
        if self.n_rr:
            z = torch.cat([z, self.rr_net((rr - self.rr_mu) / self.rr_sd)], 1)
        return self.head(z)

def predict(model, X, rr=None, bs=2048, device="cpu"):
    model.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            xb = torch.from_numpy(zscore(X[i:i + bs])).unsqueeze(1).to(device)
            rb = torch.from_numpy(np.asarray(rr[i:i + bs], np.float32)).to(device) if model.n_rr else None
            out.append(model(xb, rb).argmax(1).cpu().numpy())
    return np.concatenate(out)

def train(Xtr, ytr, Xva, yva, rrtr=None, rrva=None, epochs=25, lr=1e-3, bs=256, seed=0, device="cpu", verbose=True):
    torch.manual_seed(seed); np.random.seed(seed)
    n_rr = 0 if rrtr is None else rrtr.shape[1]
    model = ECGCNN(n_rr=n_rr).to(device)
    if n_rr:                                                 # estandarizar RR con estadisticos SOLO de entrenamiento (Tema 2)
        model.rr_mu.copy_(torch.from_numpy(rrtr.mean(0))); model.rr_sd.copy_(torch.from_numpy(rrtr.std(0) + 1e-6))
    cnt = np.bincount(ytr, minlength=4).astype(float)
    w = cnt.sum() / (4 * np.maximum(cnt, 1))               # pesos ~ 1/frecuencia (clases desbalanceadas)
    loss_fn = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32, device=device))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    Xt = torch.from_numpy(zscore(Xtr)).unsqueeze(1); yt = torch.from_numpy(ytr)
    Rt = torch.from_numpy(np.asarray(rrtr, np.float32)) if n_rr else None
    best, best_state = -1, None
    for ep in range(epochs):
        model.train(); perm = torch.randperm(len(Xt)); tot = 0.0
        for i in range(0, len(Xt), bs):
            idx = perm[i:i + bs]
            opt.zero_grad()
            loss = loss_fn(model(Xt[idx].to(device), Rt[idx].to(device) if n_rr else None), yt[idx].to(device))
            loss.backward(); opt.step(); tot += loss.item() * len(idx)
        f1 = f1_score(yva, predict(model, Xva, rrva, device=device), average="macro", labels=[0, 1, 2, 3], zero_division=0)
        if f1 > best:
            best, best_state = f1, {k: v.clone() for k, v in model.state_dict().items()}
        if verbose: print(f"epoca {ep + 1:02d}  loss_media={tot / len(Xt):.3f}  macroF1_val={f1:.3f}")
    model.load_state_dict(best_state)
    return model, best

def metrics(y, p):
    labs = [0, 1, 2, 3]
    return dict(acc=float((y == p).mean()),
                bal_acc=float(balanced_accuracy_score(y, p)),
                macro_f1=float(f1_score(y, p, average="macro", labels=labs, zero_division=0)),
                recall=recall_score(y, p, labels=labs, average=None, zero_division=0).tolist(),
                ppv=precision_score(y, p, labels=labs, average=None, zero_division=0).tolist(),
                cm=confusion_matrix(y, p, labels=labs).tolist())
