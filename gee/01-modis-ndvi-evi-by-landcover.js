// =====================================================================
// Acailandia (MA, Brazil): vegetation seasonality, droughts and trends
// MODIS MOD13Q1 NDVI/EVI (16 days, 250 m), 2001-2024
// Mean index per land-cover class (forest, pasture, eucalyptus)
// + CHIRPS monthly rainfall
//
// Lisboa, L. H. V.; Lisboa, E. A.; Pereira, K. S. (accepted).
// Revista Topicos.
//
// EN: Paste into the Google Earth Engine Code Editor and click Run.
//     Exports CSV time series to Google Drive for the Python analysis.
// PT: Cole no Code Editor do Google Earth Engine e clique em Run.
//     Exporta as series temporais em CSV para a analise em Python.
// =====================================================================

// ---------------------------------------------------------------------
// 1. SETTINGS / CONFIGURACOES
// ---------------------------------------------------------------------
var START = '2001-01-01';
var END = '2024-12-31';
var DRIVE_FOLDER = 'GEE-Acailandia-NDVI';
var MAPBIOMAS_ASSET =
  'projects/mapbiomas-public/assets/brazil/lulc/collection10/mapbiomas_brazil_collection10_coverage_v2';

// Municipality boundary. Prefer the IBGE mesh (CD_MUN 2100055) as asset.
// Limite municipal. Prefira a malha do IBGE (CD_MUN 2100055) como asset.
var MUNICIPALITY_ASSET = '';
var municipality = MUNICIPALITY_ASSET !== ''
  ? ee.FeatureCollection(MUNICIPALITY_ASSET)
  : ee.FeatureCollection('FAO/GAUL/2015/level2')
      .filter(ee.Filter.eq('ADM0_NAME', 'Brazil'))
      .filter(ee.Filter.inList('ADM2_NAME', ['Acailandia', 'Açailândia', 'Açailandia']));
var aoi = municipality.geometry();
print('Municipality features (expect 1):', municipality.size());

// ---------------------------------------------------------------------
// 2. STABLE LAND-COVER MASKS / MASCARAS DE COBERTURA ESTAVEL
// ---------------------------------------------------------------------
// A pixel enters a class only if it kept that class in every year of the
// period, so the index series is not mixed with land-cover change.
// Um pixel so entra na classe se manteve a mesma classe em todos os anos.
var mb = ee.Image(MAPBIOMAS_ASSET);
var years = ee.List.sequence(2001, 2023);

function stableMask(classIds) {
  var bands = years.map(function (y) {
    var b = mb.select(ee.String('classification_').cat(ee.Number(y).int().format()));
    return b.remap(classIds, ee.List.repeat(1, classIds.length), 0);
  });
  return ee.ImageCollection.fromImages(bands).min().eq(1);
}

var masks = {
  forest: stableMask([3]),        // forest formation / formacao florestal
  pasture: stableMask([15]),      // pasture / pastagem
  eucalyptus: stableMask([9])     // forest plantation / silvicultura
};

// MODIS is 250 m: keep only pixels with >= 75% of the class inside.
// MODIS tem 250 m: mantem so pixels com >= 75% da classe dentro.
var modisProj = ee.ImageCollection('MODIS/061/MOD13Q1').first().projection();
function toModis(mask) {
  return mask.unmask(0)
    .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024})
    .reproject(modisProj)
    .gte(0.75);
}
var modisMasks = {
  forest: toModis(masks.forest),
  pasture: toModis(masks.pasture),
  eucalyptus: toModis(masks.eucalyptus)
};

// ---------------------------------------------------------------------
// 3. MOD13Q1 WITH QUALITY FILTER / COM FILTRO DE QUALIDADE
// ---------------------------------------------------------------------
// SummaryQA: 0 good, 1 marginal (kept); 2 snow/ice, 3 cloudy (removed).
var modis = ee.ImageCollection('MODIS/061/MOD13Q1')
  .filterDate(START, END)
  .map(function (img) {
    var q = img.select('SummaryQA');
    var ok = q.lte(1);
    return img.select(['NDVI', 'EVI']).multiply(0.0001)
      .updateMask(ok)
      .copyProperties(img, ['system:time_start']);
  });
print('MOD13Q1 images:', modis.size());

function seriesFor(className) {
  var m = modisMasks[className];
  return modis.map(function (img) {
    var stats = img.updateMask(m).reduceRegion({
      reducer: ee.Reducer.mean().combine(ee.Reducer.count(), '', true),
      geometry: aoi, scale: 250, maxPixels: 1e13
    });
    return ee.Feature(null, {
      date: img.date().format('YYYY-MM-dd'),
      cover: className,
      ndvi: stats.get('NDVI_mean'),
      evi: stats.get('EVI_mean'),
      n_pixels: stats.get('NDVI_count')
    });
  });
}

var series = seriesFor('forest')
  .merge(seriesFor('pasture'))
  .merge(seriesFor('eucalyptus'));

// ---------------------------------------------------------------------
// 4. CHIRPS MONTHLY RAINFALL / CHUVA MENSAL
// ---------------------------------------------------------------------
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate(START, END);
var months = ee.List.sequence(0, ee.Date(END).difference(ee.Date(START), 'month').floor());
var rain = ee.FeatureCollection(months.map(function (i) {
  var d0 = ee.Date(START).advance(i, 'month');
  var total = chirps.filterDate(d0, d0.advance(1, 'month')).sum();
  var v = total.reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi,
    scale: 5566, maxPixels: 1e13}).get('precipitation');
  return ee.Feature(null, {month: d0.format('YYYY-MM'), rain_mm: v});
}));

// ---------------------------------------------------------------------
// 5. QUICK LOOK / VISUALIZACAO
// ---------------------------------------------------------------------
Map.centerObject(aoi, 9);
Map.setOptions('SATELLITE');
Map.addLayer(masks.forest.selfMask().clip(aoi), {palette: ['1f8d49']}, 'Stable forest');
Map.addLayer(masks.pasture.selfMask().clip(aoi), {palette: ['edde8e']}, 'Stable pasture');
Map.addLayer(masks.eucalyptus.selfMask().clip(aoi), {palette: ['e69f00']}, 'Stable eucalyptus');
print(ui.Chart.feature.groups(series.filter(ee.Filter.notNull(['ndvi'])), 'date', 'ndvi', 'cover')
  .setOptions({title: 'MOD13Q1 NDVI by land cover', lineWidth: 1, pointSize: 0}));

// ---------------------------------------------------------------------
// 6. EXPORTS / EXPORTACOES
// ---------------------------------------------------------------------
Export.table.toDrive({collection: series, description: 'acailandia-mod13q1-by-cover',
  folder: DRIVE_FOLDER, fileFormat: 'CSV',
  selectors: ['date', 'cover', 'ndvi', 'evi', 'n_pixels']});
Export.table.toDrive({collection: rain, description: 'acailandia-chirps-monthly',
  folder: DRIVE_FOLDER, fileFormat: 'CSV', selectors: ['month', 'rain_mm']});
