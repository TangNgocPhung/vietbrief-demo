// Precomputed outputs of the fine-tuned mT5-small and ViT5-base checkpoints (run04/best)
// on the six library samples. Regenerate with scripts/generate_model_examples.py.
export const modelExamples = {
  "generatedAt": "2026-12-13T00:51:50+00:00",
  "checkpoint": "run04 / best",
  "examples": {
    "xlsum-robot": {
      "mt5": {
        "summary": "Môi trường và trí tuệ nhân tạo của người khuyết tật Robot sẽ cướp hết công ăn việc làm trong thế giới.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 675,
        "used_tokens": 512,
        "seconds": 13.131,
        "device": "cpu",
        "truncated": true,
        "warnings": [
          "Bài có 675 token; chỉ 512 token đầu được đọc. Thông tin cuối bài có thể bị bỏ sót."
        ]
      },
      "vit5": {
        "summary": "Tại London Fashion Week 2018, công ty thiết kế robot OhmniLabs đã giới thiệu chiếc robot đầu tiên của mình ra sân khấu.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 440,
        "used_tokens": 440,
        "seconds": 6.679,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    },
    "xlsum-intel": {
      "mt5": {
        "summary": "Một chiếc máy tính xách tay cầm tay vào TV để cắm điện thoại.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 408,
        "used_tokens": 408,
        "seconds": 6.403,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      },
      "vit5": {
        "summary": "Intel vừa tung ra sản phẩm máy tính xách tay Classmate với giá khoảng 300USD.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 217,
        "used_tokens": 217,
        "seconds": 3.691,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    },
    "xlsum-green": {
      "mt5": {
        "summary": "Một nhà hoạch định chính sách môi trường của Trung Quốc đã bị cáo buộc vi phạm quy định xử lý nước thải.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 651,
        "used_tokens": 512,
        "seconds": 8.63,
        "device": "cpu",
        "truncated": true,
        "warnings": [
          "Bài có 651 token; chỉ 512 token đầu được đọc. Thông tin cuối bài có thể bị bỏ sót."
        ]
      },
      "vit5": {
        "summary": "Chính phủ Trung Quốc đã bắt đầu phạt 30 công ty nước ngoài vì tiếp tục gây ô nhiễm môi trường trong mùa hè này.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 344,
        "used_tokens": 344,
        "seconds": 3.843,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    },
    "education": {
      "mt5": {
        "summary": "Một trường đại học tại Thành phố Hồ Chí Minh triển khai thư viện số nhằm hỗ trợ sinh viên tự học.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 448,
        "used_tokens": 448,
        "seconds": 8.08,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      },
      "vit5": {
        "summary": "Thư viện số của Đại học Quốc gia TP. Hồ Chí Minh sẽ được mở rộng để phục vụ sinh viên năm cuối.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 215,
        "used_tokens": 215,
        "seconds": 4.226,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    },
    "technology": {
      "mt5": {
        "summary": "Một nhóm sinh viên phát triển ứng dụng chuyển giọng nói tiếng Việt thành văn bản.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 397,
        "used_tokens": 397,
        "seconds": 6.726,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      },
      "vit5": {
        "summary": "Ứng dụng chuyển giọng nói tiếng Việt thành văn bản đang được thử nghiệm tại Việt Nam.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 197,
        "used_tokens": 197,
        "seconds": 2.262,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    },
    "environment": {
      "mt5": {
        "summary": "Một địa phương ven biển triển khai chương trình phục hồi rừng ngập mặn để tạo nơi sinh sống cho người dân.",
        "model": "mt5",
        "label": "mT5-small",
        "input_tokens": 428,
        "used_tokens": 428,
        "seconds": 8.058,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      },
      "vit5": {
        "summary": "Một chương trình phục hồi rừng ngập mặn đang được triển khai tại một số địa phương ven biển miền Trung Việt Nam.",
        "model": "vit5",
        "label": "ViT5-base",
        "input_tokens": 207,
        "used_tokens": 207,
        "seconds": 2.913,
        "device": "cpu",
        "truncated": false,
        "warnings": []
      }
    }
  }
};
