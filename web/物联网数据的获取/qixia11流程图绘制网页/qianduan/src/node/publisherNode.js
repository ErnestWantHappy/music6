import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class publisherNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745501004520" class="icon" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="4372" width="64" height="64"><path d="M408.9856 791.2448c-23.2448 0-42.0864 18.7392-42.0864 41.8816s18.8416 41.8816 42.0864 41.8816h18.7392c23.2448 0 42.0864-18.7392 42.0864-41.8816s-18.8416-41.8816-42.0864-41.8816h-18.7392z m149.8112 0c-23.2448 0-42.0864 18.7392-42.0864 41.8816s18.8416 41.8816 42.0864 41.8816h18.7392c23.2448 0 42.0864-18.7392 42.0864-41.8816s-18.8416-41.8816-42.0864-41.8816h-18.7392z m149.8112 0c-23.2448 0-42.0864 18.7392-42.0864 41.8816s18.8416 41.8816 42.0864 41.8816h103.0144c23.2448 0 42.0864-18.7392 42.0864-41.8816s-18.8416-41.8816-42.0864-41.8816H708.608zM166.7072 567.808c-3.584 0-6.7584 1.9456-8.3968 5.12l-28.0576 55.808c-1.4336 2.8672-1.3312 6.3488 0.4096 9.0112 1.7408 2.7648 4.7104 4.4032 7.9872 4.4032h748.4416c3.072 0 5.9392-1.536 7.68-3.9936 1.7408-2.4576 2.1504-5.7344 1.024-8.6016l-21.0944-55.808a9.216 9.216 0 0 0-8.8064-6.0416H166.7072z m676.7616-93.0816h49.152a56.2176 56.2176 0 0 1 51.0976 32.5632L1003.52 637.44v330.752c0 30.8224-25.1904 55.808-56.2176 55.808H76.6976C45.6704 1024 20.48 999.0144 20.48 968.192V638.976l59.904-131.3792c9.1136-19.968 29.0816-32.768 51.2-32.768h48.9472c-0.6144-3.072-0.9216-6.144-0.9216-9.3184V46.592c0-25.7024 20.992-46.592 46.7968-46.592 25.8048 0 46.7968 20.7872 46.7968 46.592v418.9184c0 3.1744-0.3072 6.3488-0.9216 9.3184H751.616c-0.6144-3.072-0.9216-6.144-0.9216-9.3184V46.592c0-25.7024 20.992-46.592 46.7968-46.592 25.8048 0 46.7968 20.7872 46.7968 46.592v418.9184c0.1024 3.1744-0.2048 6.2464-0.8192 9.216z" p-id="4373" fill="#1296db"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>物联网网关</div>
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
      graphModel.eventCenter.emit('custom:publisher-click', model);
    };
  }
}

class publisherNodeModel extends HtmlNodeModel {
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
  type: 'publisher-node',
  view: publisherNode,
  model: publisherNodeModel,
};