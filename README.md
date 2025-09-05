# Loc Images

Updates `<img>` and `<source>` paths to `/kr/...` using a localized image URL list.<br />
Copy the image list from Screen Radar into `list.txt`, put it next to `index.html`, and run the tool in that folder.

## Setup
**1. Save `loc-images.py` in:**
```
/path/to/...
```

**2. Make the script executable**
```
chmod +x /path/to/loc-images.py
```

**3. Add a shortcut to your path (Optional)**
```
ln -s /path/to/loc-images.py /usr/local/bin/loc-images
```

## Usage
**1. Create `list.txt` with the image URLs and place it in the same folder as `index.html`.**
> Image filenames should end with one of `_xsmall`, `_small`, `_medium`, `_large`, `_xlarge` and a valid extension `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`.
```
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_large.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_large_2x.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_medium.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_medium_2x.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_small.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/battery/image_file__abcd1e23fg4h_small_2x.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_large.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_large_2x.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_medium.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_medium_2x.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_small.jpg
https://branch.preview.hnnhiohc.com/kr/phone/images/overview/highlights/image_file__abcd1e23fg4h_small_2x.jpg
```

**2. Run from the folder that contains `index.html`**
- Writes a preview file `index.pre.html`
```
loc-images
```
- Update `index.html` in place
```
loc-images -r
```
- Keep the `/v/` path when rewriting (e.g., `/kr/phone/aa/images/...`)
```
loc-images --keep-v -r
```
- Use a different list filename
```
loc-images my-list -r         # writes index.pre.html
loc-images my-list.txt -r     # updates index.html in place
```

## Help
Show available commands.
```
loc-images help
```