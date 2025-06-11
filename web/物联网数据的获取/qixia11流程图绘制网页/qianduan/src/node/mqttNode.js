import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class mqttNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745501120370" class="icon" viewBox="0 0 1408 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="5432" width="64" height="64"><path d="M660.053333 0c-208.938667 0-379.733333 157.077333-394.56 356.010667C111.872 398.464 0 528.64 0 682.666667c0 181.674667 155.669333 330.944 352 341.333333h660.053333C1230.570667 1024 1408 842.474667 1408 618.666667c0-215.765333-173.802667-391.466667-392.96-404.138667C950.4 87.552 816 0 660.053333 0zM405.333333 448c0-35.349333 28.8-64 63.914667-64h469.504a64 64 0 0 1 0 128H469.248A64 64 0 0 1 405.333333 448z m0 170.666667c0-35.349333 28.8-64 63.914667-64h469.504a64 64 0 0 1 0 128H469.248A64 64 0 0 1 405.333333 618.666667z m0 170.666666c0-35.349333 28.8-64 63.914667-64h469.504a64 64 0 0 1 0 128H469.248A64 64 0 0 1 405.333333 789.333333z" fill="#1296db" p-id="5433"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>MQTT</div>
        </div>
      </div>
    `;
    el.innerHTML = html;
    rootEl.innerHTML = '';
    rootEl.appendChild(el);
    // @ts-ignore
    window.stop = (ev) => {
      ev.stopPropagation();
    };
    // @ts-ignore
    window.setData = () => {
      const { graphModel, model } = this.props;
      graphModel.eventCenter.emit('custom:mqtt-click', model);
    };
  }
}

class mqttNodeModel extends HtmlNodeModel {
  getNodeStyle() {
    const style = super.getNodeStyle();
    style.strokeWidth = 0.1;
    return style;
  }
  initNodeData(data) {
    super.initNodeData(data);
    this.text.editable = false;
    this.width = 120;
    this.height = 100;
    // No connection rules by default
    this.sourceRules = [];
    this.targetRules = [];
  }
  setAttributes() {
    let that = this;
  }
}

export default {
  type: 'mqtt-node',
  view: mqttNode,
  model: mqttNodeModel,
};