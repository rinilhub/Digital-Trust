# Project UML Diagram

```mermaid
classDiagram
    class App {
        +upload()
        +verify()
        +index()
    }

    class AI_Predictor {
        +predict_fake(image_path)
    }

    class GramNetPredictor {
        +features: nn.Sequential
        +classifier: nn.Sequential
        +forward(x)
    }

    class BlockchainLedger {
        +chain: list
        +add_record(record_data)
        +verify_integrity()
        +get_record_by_hash(doc_hash)
    }

    class QR_Generator {
        +generate_verification_qr(doc_id, img_hash, tx_id, issuer, output_path)
    }

    class MFA_Service {
        +generate_otp(session_id)
        +verify_otp(session_id, otp)
    }

    App --> AI_Predictor : Uses for detection
    AI_Predictor --> GramNetPredictor : Uses for inference
    App --> BlockchainLedger : Records valid documents
    App --> QR_Generator : Generates secure codes
    App --> MFA_Service : Verifies identity
```
