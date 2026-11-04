import { useResource } from '../api/useResource.js';
import { query as apiQuery } from '../api/client.js';
import { Pagination } from '../components/Pagination.jsx';
import {
  ArrowUpRight,
  Bike,
  BookOpen,
  ChevronDown,
  Grid2X2,
  Laptop,
  Leaf,
  Search,
  Shirt,
  SlidersHorizontal,
  UserRound,
  X,
} from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { useApp } from '../app/context.js';
import { Button, Empty } from '../components/common.jsx';
import { Modal } from '../components/Modal.jsx';
import { CATEGORIES } from '../constants.js';

const categoryIcons = [Laptop, BookOpen, Leaf, Bike, Shirt];

export function Marketplace() {
  const [category, setCategory] = useState('全部');
  const [keyword, setKeyword] = useState('');
  const [query, setQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [range, setRange] = useState({ min: '', max: '' });
  const [showPrice, setShowPrice] = useState(false);
  const [priceDraft, setPriceDraft] = useState({ min: '', max: '' });
  const [sort, setSort] = useState('new');
  const [error, setError] = useState('');
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [category, query, range.min, range.max, sort]);
  const { data, error: loadError } = useResource(
    apiQuery('/items', {
      q: query,
      category: category === '全部' ? '' : category,
      minimum: range.min,
      maximum: range.max,
      sort,
      page,
    }),
  );
  const items = data?.rows || [];
  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <h1>
            让闲置，遇见
            <br />
            <span>下一段校园时光。</span>
          </h1>
          <p>
            一本读完的书，一辆陪你上课的单车。
            <br />
            把用过的喜欢，交给下一位需要的同学。
          </p>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="hero-product hero-books">
            <img src="/images/books.svg" alt="" />
          </div>
          <div className="hero-product hero-headphones">
            <img src="/images/headphones.svg" alt="" />
          </div>
          <span className="hero-spark">✳</span>
        </div>
      </section>
      <section id="goods" className="goods-section">
        <div className="filter-row">
          <div className="category-tabs">
            {['全部', ...CATEGORIES].map((label, index) => {
              const Icon = index ? categoryIcons[index - 1] : Grid2X2;
              return (
                <button
                  key={label}
                  className={category === label ? 'selected' : ''}
                  onClick={() => setCategory(label)}
                >
                  <Icon size={16} />
                  {label}
                </button>
              );
            })}
          </div>
          <div className="filter-controls">
            <div className="price-filter">
              <button
                className={'filter-button ' + (range.min || range.max ? 'applied' : '')}
                onClick={() => setShowPrice(!showPrice)}
              >
                <SlidersHorizontal size={15} />
                价格范围
                <ChevronDown size={13} />
              </button>
              {showPrice && (
                <form
                  className="filter-popover"
                  onSubmit={(event) => {
                    event.preventDefault();
                    if (
                      (priceDraft.min !== '' && +priceDraft.min < 0) ||
                      (priceDraft.max !== '' && +priceDraft.max < 0) ||
                      (priceDraft.min !== '' &&
                        priceDraft.max !== '' &&
                        +priceDraft.min > +priceDraft.max)
                    ) {
                      setError('请输入有效价格区间，最低价不能高于最高价');
                      return;
                    }
                    setRange(priceDraft);
                    setError('');
                    setShowPrice(false);
                  }}
                >
                  <strong>价格区间（元）</strong>
                  <div>
                    <input
                      aria-label="最低价"
                      placeholder="最低价"
                      type="number"
                      step="0.01"
                      value={priceDraft.min}
                      onChange={(event) =>
                        setPriceDraft({ ...priceDraft, min: event.target.value })
                      }
                    />
                    <span>—</span>
                    <input
                      aria-label="最高价"
                      placeholder="最高价"
                      type="number"
                      step="0.01"
                      value={priceDraft.max}
                      onChange={(event) =>
                        setPriceDraft({ ...priceDraft, max: event.target.value })
                      }
                    />
                  </div>
                  {error && <p className="field-error">{error}</p>}
                  <Button>应用筛选</Button>
                </form>
              )}
            </div>
            <div className="sort-filter">
              <select
                aria-label="商品排序"
                value={sort}
                onChange={(event) => setSort(event.target.value)}
              >
                <option value="new">最新发布</option>
                <option value="low">价格从低到高</option>
                <option value="high">价格从高到低</option>
              </select>
              <ChevronDown size={16} aria-hidden="true" />
            </div>
            <button
              className="search-trigger"
              type="button"
              aria-label="搜索校园好物"
              title="搜索"
              aria-haspopup="dialog"
              aria-expanded={showSearch}
              onClick={() => setShowSearch(true)}
            >
              <Search size={20} aria-hidden="true" />
            </button>
            {showSearch && (
              <Modal title="搜索校园好物" onClose={() => setShowSearch(false)}>
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    setQuery(keyword);
                    setShowSearch(false);
                  }}
                >
                  <label className="field">
                    关键词
                    <input
                      autoFocus
                      aria-label="搜索关键词"
                      value={keyword}
                      onChange={(event) => setKeyword(event.target.value)}
                    />
                  </label>
                  <div className="modal-actions">
                    <Button type="submit">
                      <Search size={17} aria-hidden="true" />
                      搜索
                    </Button>
                  </div>
                </form>
              </Modal>
            )}
          </div>
        </div>
        {(query || range.min || range.max || category !== '全部') && (
          <div className="results-line">
            <button
              onClick={() => {
                setCategory('全部');
                setQuery('');
                setKeyword('');
                setRange({ min: '', max: '' });
                setPriceDraft({ min: '', max: '' });
              }}
            >
              清除筛选 <X size={13} />
            </button>
          </div>
        )}
        {items.length ? (
          <div className="product-grid">
            {items.map((item) => (
              <ProductCard key={item.id} item={item} />
            ))}
          </div>
        ) : (
          <Empty
            title="暂无符合条件的商品"
            description={loadError || (data ? '换一个关键词或筛选条件试试看。' : '正在读取商品…')}
          />
        )}
        <Pagination data={data} onChange={setPage} />
      </section>
    </>
  );
}

function ProductCard({ item }) {
  const { user } = useApp();
  return (
    <a className="product-card" href={'#/item/' + item.id}>
      <div className="product-image">
        <img loading="lazy" src={item.image} alt={item.title} />
        <span className="condition-tag">{item.condition || '闲置好物'}</span>
        {item.sellerId === user?.id && (
          <span className="my-tag" role="img" aria-label="我的商品" title="我的商品">
            <UserRound size={16} aria-hidden="true" />
          </span>
        )}
        <span className="product-image-arrow">
          <ArrowUpRight size={18} />
        </span>
      </div>
      <div className="product-body">
        <h3>{item.title}</h3>
        <div className="price-row">
          <strong>
            <small>¥</small>
            {Number(item.price).toLocaleString('zh-CN')}
          </strong>
        </div>
      </div>
    </a>
  );
}
