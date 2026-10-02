import { useEffect, useRef, useState } from "react";
import Map from "ol/Map";
import View from "ol/View";
import TileLayer from "ol/layer/Tile";
import VectorLayer from "ol/layer/Vector";
import XYZ from "ol/source/XYZ";
import VectorSource from "ol/source/Vector";
import Feature from "ol/Feature";
import Point from "ol/geom/Point";
import { fromLonLat } from "ol/proj";
import { Style, Circle, Fill, Stroke, Text } from "ol/style";
import type { Park } from "./types";
import "ol/ol.css";

export default function ParkingMap({
  parks,
  selected,
  onSelect,
}: {
  parks: Park[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const element = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const source = useRef(new VectorSource());
  const selectRef = useRef(onSelect);
  const [tileError, setTileError] = useState(false);
  useEffect(() => {
    selectRef.current = onSelect;
  }, [onSelect]);
  useEffect(() => {
    const tiles = new XYZ({
      url: "https://mapapi.geodata.gov.hk/gs/api/v1.0.0/xyz/basemap/WGS84/{z}/{x}/{y}.png",
      minZoom: 10,
      maxZoom: 20,
      crossOrigin: "anonymous",
      attributions:
        'Map from Lands Department · <a href="https://portal.csdi.gov.hk/" target="_blank" rel="noreferrer">CSDI Portal</a> · <a href="https://tools.csdi.gov.hk/csdi-webpage/doc/TNC" target="_blank" rel="noreferrer">Terms of use</a>',
    });
    tiles.on("tileloaderror", () => setTileError(true));
    const map = new Map({
      target: element.current!,
      layers: [
        new TileLayer({ source: tiles }),
        new VectorLayer({ source: source.current }),
      ],
      view: new View({
        center: fromLonLat([114.13, 22.36]),
        zoom: 11,
        minZoom: 10,
        maxZoom: 19,
      }),
    });
    map.on("singleclick", (event) => {
      map.forEachFeatureAtPixel(event.pixel, (feature) => {
        selectRef.current(String(feature.getId()));
        return true;
      });
    });
    map.on("pointermove", (event) => {
      map.getTargetElement().style.cursor = map.hasFeatureAtPixel(event.pixel)
        ? "pointer"
        : "";
    });
    mapRef.current = map;
    return () => {
      map.setTarget(undefined);
      map.dispose();
      mapRef.current = null;
    };
  }, []);
  useEffect(() => {
    source.current.clear();
    source.current.addFeatures(
      parks.map((park) => {
        const feature = new Feature(
          new Point(fromLonLat([park.longitude, park.latitude])),
        );
        feature.setId(park.id);
        const value =
          park.availability.find((a) => a.type_code === "P") ||
          park.availability[0];
        const usable = value?.can_operate;
        feature.setStyle(
          new Style({
            image: new Circle({
              radius: selected === park.id ? 23 : 18,
              fill: new Fill({
                color:
                  selected === park.id
                    ? "#e67835"
                    : usable
                      ? "#284f45"
                      : "#8e948e",
              }),
              stroke: new Stroke({ color: "#fff", width: 3 }),
            }),
            text: new Text({
              text: value?.occupancy.exact
                ? String(value.occupancy.effective)
                : "P",
              font: "600 13px system-ui",
              fill: new Fill({ color: "#fff" }),
            }),
          }),
        );
        return feature;
      }),
    );
  }, [parks, selected]);
  useEffect(() => {
    const feature = selected ? source.current.getFeatureById(selected) : null;
    if (feature)
      mapRef.current
        ?.getView()
        .animate({
          center: (feature.getGeometry() as Point).getCoordinates(),
          zoom: 14,
          duration: 350,
        });
  }, [selected]);
  return (
    <div className="map-wrap">
      <div
        ref={element}
        className="map"
        role="region"
        aria-label="Hong Kong car park map"
      />
      <div className="map-key">
        <span className="dot" /> Ready <span className="dot grey" /> Unavailable
      </div>
      {tileError ? (
        <p className="map-warning">
          Some map tiles could not load. You can still use the car park list.
        </p>
      ) : null}
      <div className="map-brand">
        <img
          src="https://api.hkmapservice.gov.hk/mapapi/landsdlogo.jpg"
          alt="Lands Department"
        />{" "}
        Map from Lands Department
      </div>
    </div>
  );
}
