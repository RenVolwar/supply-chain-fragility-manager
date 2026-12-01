-- Daily GDELT event features for regions around key shipping chokepoints
WITH events AS (
  SELECT
    PARSE_DATE('%Y%m%d', CAST(DIV(DATEADDED, 1000000) AS STRING)) AS date,
    CASE
      WHEN ActionGeo_CountryCode IN ('YM','SO','DJ','ER')                     THEN 'red_sea'
      WHEN ActionGeo_CountryCode IN ('IS','GZ','WE','LE')                     THEN 'levant'
      WHEN ActionGeo_CountryCode IN ('IR','IZ','MU','AE','SA','QA','KU','BA') THEN 'gulf'
      WHEN ActionGeo_CountryCode IN ('RS','UP')                               THEN 'black_sea'
      WHEN ActionGeo_CountryCode = 'TW'                                       THEN 'taiwan'
      ELSE 'other'
    END AS region,
    QuadClass,
    CAST(EventRootCode AS STRING) AS root_code,
    GoldsteinScale,
    NumMentions,
    AvgTone
  FROM `gdelt-bq.gdeltv2.events`
  WHERE DATEADDED >= 20181201000000
    AND IsRootEvent = 1
)
SELECT
  date,
  region,
  COUNT(*)                                  AS n_events,
  COUNTIF(QuadClass = 4)                    AS n_material_conflict,
  COUNTIF(root_code IN ('18','19','20'))    AS n_violent,
  SUM(IF(QuadClass = 4, NumMentions, 0))    AS conflict_mentions,
  ROUND(AVG(GoldsteinScale), 3)             AS avg_goldstein,
  ROUND(AVG(AvgTone), 3)                    AS avg_tone
FROM events
GROUP BY date, region
ORDER BY date, region;