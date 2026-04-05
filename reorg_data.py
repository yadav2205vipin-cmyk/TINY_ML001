import os
import shutil

base_dir = r"c:\Users\Vipin\OneDrive\Desktop\TINY ML\dataset"
for split in ["train", "val"]:
    split_dir = os.path.join(base_dir, split)
    if os.path.exists(split_dir):
        for class_dir in os.listdir(split_dir):
            src_class_dir = os.path.join(split_dir, class_dir)
            if not os.path.isdir(src_class_dir):
                continue
            dst_class_dir = os.path.join(base_dir, class_dir)
            if not os.path.exists(dst_class_dir):
                os.makedirs(dst_class_dir)
            for f in os.listdir(src_class_dir):
                src_file = os.path.join(src_class_dir, f)
                dst_file = os.path.join(dst_class_dir, f)
                if not os.path.exists(dst_file):
                    shutil.move(src_file, dst_file)
        try:
            shutil.rmtree(split_dir)
        except Exception as e:
            print(f"Could not remove {split_dir}: {e}")
print("Dataset reorganized successfully!")
