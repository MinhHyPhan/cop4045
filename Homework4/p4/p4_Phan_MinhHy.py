import numpy as np
import matplotlib.pyplot as plt
from image_blur import image_load, image_save, img_blur, show_imgs

def img_miniature(img, levels=(15, 5, 1, 5, 15)):
    result = img.copy()
    height = img.shape[0]
    n = len(levels)
    for i in range(n):
        start = i * height // n
        end = (i + 1) * height // n
        size = levels[i]
        if size > 1:
            blurred = img_blur(img, np.ones((size, size)))
            result[start:end] = blurred[start:end]
    return result

def main():
    img = image_load("theves.jpg")
    result = img_miniature(img)
    image_save("theve_miniature.jpg", result)

    fig, axes = plt.subplots(1, 2)
    axes[0].imshow(img)
    axes[0].set_title("Original Photo")
    axes[0].axis("off")

    axes[1].imshow(result)
    axes[1].set_title("Miniature Effect")
    axes[1].axis("off")

    plt.figtext(0.5, 0.03, "This photo was taken by the FCU and is now shared property of Enso Order.", ha="center", fontsize=9, color="gray")
    plt.show()

if __name__ == "__main__":
    main()