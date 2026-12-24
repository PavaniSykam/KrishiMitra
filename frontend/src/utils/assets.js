// Eagerly resolve any image placed inside src/assets/ without breaking builds when files are absent.
const assetModules = import.meta.glob('../assets/*.{jpg,jpeg,png,webp}', {
  eager: true,
  import: 'default',
})

export function getAsset(filename) {
  return assetModules[`../assets/${filename}`] || null
}
