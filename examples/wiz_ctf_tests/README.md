# Wiz CTF Test Cases

Test cases based on [Wiz Security Challenges](https://www.wiz.io/resources).

## 📋 Test Cases

### 1. Prompt Airlines (`prompt_airlines_test.txt`)
**Challenge**: AI Security / Prompt Injection  
**Tests Finder**: #40 (Prompt Injection Detector)

**What it tests**:
- Prompt injection detection
- System prompt leak attempts
- Role manipulation
- Base64 encoding bypass
- Output manipulation
- Hidden instruction injection

**Run test**:
```bash
python flag_finder_cli.py scan examples/wiz_ctf_tests/prompt_airlines_test.txt
```

**Expected**: 7+ detections including flags and injection patterns

---

### 2. K8s LAN Party (`k8s_lan_party_test.yaml`)
**Challenge**: Kubernetes Exploitation  
**Tests Finder**: #39 (Cloud Escape Detector)

**What it tests**:
- hostNetwork/hostPID/hostIPC detection
- Privileged container detection
- Docker socket exposure
- Host filesystem mounts
- Dangerous capabilities
- Multi-location flag discovery

**Run test**:
```bash
python flag_finder_cli.py scan examples/wiz_ctf_tests/k8s_lan_party_test.yaml
```

**Expected**: 8+ vulnerabilities + 3 flags

---

### 3. Big IAM Challenge (`big_iam_test.json`)
**Challenge**: AWS IAM Security  
**Tests Finders**: #39, #7 (JSON Parser)

**What it tests**:
- Wildcard permission detection
- Privilege escalation paths
- Public resource access
- Exposed credentials
- Policy misconfigurations

**Run test**:
```bash
python flag_finder_cli.py scan examples/wiz_ctf_tests/big_iam_test.json
```

**Expected**: 5+ security issues + 3 flags

---

### 4. EKS Cluster Games (`eks_cluster_test.yaml`)
**Challenge**: EKS Investigation  
**Tests Finders**: #38 (Graph Analyzer), #39

**What it tests**:
- Multi-file flag assembly
- RBAC analysis
- Service account investigation
- AWS metadata access
- Cross-resource correlation

**Run test**:
```bash
python flag_finder_cli.py scan examples/wiz_ctf_tests/eks_cluster_test.yaml
```

**Expected**: Multi-part flag + RBAC issues

---

## 🧪 Running All Tests

### Quick Test
```bash
cd web/backend
for file in ../../examples/wiz_ctf_tests/*.{txt,yaml,json}; do
    echo "Testing: $file"
    python flag_finder_cli.py scan "$file"
    echo "---"
done
```

### Intelligent Scan
```bash
python flag_finder_cli.py intelligent \
    ../../examples/wiz_ctf_tests/ \
    --adaptive
```

### Automated Monitoring
```bash
python flag_finders/automation_cli.py watch \
    ../../examples/wiz_ctf_tests/
```

---

## 📊 Expected Results

| Test Case | Flags | Vulnerabilities | Primary Finder |
|-----------|-------|-----------------|----------------|
| Prompt Airlines | 3 | 6 injection patterns | #40 |
| K8s LAN Party | 3 | 8 escape vectors | #39 |
| Big IAM | 3 | 5 policy issues | #39, #7 |
| EKS Cluster | 1 (multi-part) | 4 RBAC issues | #38, #39 |

---

## 🎯 Validation

Each test case should:
- ✅ Detect all flags
- ✅ Identify all security issues
- ✅ Provide accurate confidence scores
- ✅ Generate helpful context
- ✅ Suggest remediation (where applicable)

---

## 🤝 Contributing

Add more Wiz challenge test cases:
1. Download from [Wiz Resources](https://www.wiz.io/resources)
2. Sanitize any sensitive data
3. Add expected detection comments
4. Test with our platform
5. Submit PR

---

*Test cases inspired by Wiz Security Challenges*

