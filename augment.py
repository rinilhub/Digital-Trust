import Augmentor
import glob


# for filename in glob.iglob('FAKE',recursive=True):
#     p = Augmentor.Pipeline(filename, output_directory = "aug_ele_fake")
    
p=Augmentor.Pipeline("D:\MainProject3\imagefakeqr\data\FAKE",output_directory="aug_ele_fake")
p.rotate(probability=0.2, max_left_rotation=2, max_right_rotation=2)
p.zoom(probability=0.2, min_factor=1.1, max_factor=1.2)
p.skew(probability=0.2)
p.random_distortion(probability=0.2, grid_width=100, grid_height=100, magnitude=1)
p.shear(probability=0.2, max_shear_left=2, max_shear_right=2)
p.crop_random(probability=0.2, percentage_area=0.8)
p.flip_random(probability=0.2)
p.sample(100)