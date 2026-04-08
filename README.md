# AI-Driven Digital Trust and Verification Framework (College MVP)

## Project Overview
This academic prototype demonstrates a multifaceted trust framework designed to combat digital forgery through a combination of Deep Learning, Blockchain-style immutable ledgers, and Multi-Factor Authentication (MFA).

### Core Features
1.  **AI Fake Detection**: Uses a pretrained ResNet18 CNN combined with **Gram-matrix-based texture correlation** to detect GAN-generated or tampered images.
2.  **Immutable Ledger**: A simulated blockchain that stores document hashes and metadata in a hash-chained append-only structure.
3.  **QR Trust Seals**: Generates QR codes containing document metadata, image hashes, and blockchain transaction IDs.
4.  **End-to-End Verification**: Validates the physical document against the QR seal, re-verifies ledger integrity, re-runs AI scans, and enforces MFA via OTP.
5.  **Offline Verification Fallback**: Supports limited trust verification based on hash consistency when the blockchain ledger is unreachable.

## Tech Stack
- **Backend**: Python 3 (Flask)
- **AI/ML**: PyTorch, TorchVision (Gram-matrix logic)
- **Blockchain**: Simulated Local JSON Ledger with SHA-256 Chaining
- **QR Engine**: qrcode + OpenCV
- **Database**: Simulated file-based persistence
- **Frontend**: HTML5, Vanilla CSS3 (Modern, Academic Design)

## Academic Evaluation Notes
- **MVP Prototype**: This is a conceptual demonstration and not a production-grade security system.
- **Simulated Blockchain**: The ledger is file-based for demonstration ease but maintains exact architectural principles (previous hash linkage, SHA-256 integrity).
- **AI Logic**: Gram-matrix analysis is implemented to capture high-frequency texture anomalies common in synthetic imagery.

## Setup and Run
1. Install dependencies:
   ```bash
   pip install flask torch torchvision opencv-python qrcode[pil]
   ```
2. Run the application:
   ```bash
   python app.py
   ```
3. Open `http://localhost:5000` in your browser.

## Logic Overview
- **Upload**: Run AI -> Calculate Hash -> Add to Ledger -> Generate QR.
- **Verify**: Scan QR -> Compare Hash -> Verify Chain -> Run AI -> OTP Check -> Result.

---
Built for Academic Evaluation 2026.
